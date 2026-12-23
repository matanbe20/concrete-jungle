"""Cut buildings, ground, markings and street furniture into 512 m tiles -> data/work/tiles/*.npz"""
import concurrent.futures as cf, gzip, json, math, sys, time, collections
import numpy as np, shapely, mapbox_earcut as earcut
from shapely import STRtree
import met, library, washington, bridges, duffy, terminal, wtc, hudson, subway, rock, yards, bethesda, belvedere; from config import *
TS, CELL = 512, 8
CLS = {k: i for i, k in enumerate("road sidewalk plaza grass path court white yellow curb deck pier pool track lake bulkhead dirt bed sand rock granite timber esplanade cycle deckedge riprap under".split())}
_dem = None
def Z(x, y): return hudson.level(x, y, wtc.level(x, y, rock.level(x, y, duffy.level(x, y, yards.level(x, y, bethesda.level(x, y, belvedere.level(x, y, raw_z(x, y))))))))
def raw_z(x, y):
    global _dem
    if _dem is None: _dem = (np.load(WORK / "dem.npy", mmap_mode="r"), json.loads((WORK / "dem.json").read_text()))
    a, m = _dem; c = np.clip((np.asarray(x) - m["x0"]) / 2, 0, a.shape[1] - 1.001); r = np.clip((m["y1"] - np.asarray(y)) / 2, 0, a.shape[0] - 1.001)
    c0, r0 = c.astype(int), r.astype(int); fc, fr = c - c0, r - r0
    return (a[r0, c0] * (1 - fc) + a[r0, c0 + 1] * fc) * (1 - fr) + (a[r0 + 1, c0] * (1 - fc) + a[r0 + 1, c0 + 1] * fc) * fr

def nd(name):
    with gzip.open(RAW / f"{name}.ndjson.gz", "rt", encoding="utf8") as f:
        for l in f: yield json.loads(l)
def local(g): return shapely.transform(g, lambda c: np.column_stack(to_m.transform(c[:, 0], c[:, 1])) - (OX, OY))
def load(name, geomkey="geometry"):
    F = [f for f in nd(name) if f.get("geometry")]; g = shapely.from_geojson([json.dumps(f["geometry"]) for f in F]); g = local(g)
    bad = ~shapely.is_valid(g); g[bad] = shapely.make_valid(g[bad]); return g, [f["properties"] for f in F]
def polys(g): return [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and not p.is_empty] if g.geom_type != "GeometryCollection" else [q for p in g.geoms for q in polys(p)]

# ---------- mesh accumulator ----------
class Mesh:
    def __init__(s): s.V, s.C, s.I, s.n = [], [], [], 0
    def add(s, v, c, i): s.V.append(np.asarray(v, "f8")); s.C.append(np.full(len(v), CLS[c], "u1")); s.I.append(np.asarray(i, "i8").reshape(-1, 3) + s.n); s.n += len(v)
    def poly(s, p, c, zf):
        rings = [np.asarray(p.exterior.coords)[:-1, :2]] + [np.asarray(r.coords)[:-1, :2] for r in p.interiors]
        v = np.concatenate(rings); t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        if not len(t): return
        a = v[t]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); t[cr < 0] = t[cr < 0][:, ::-1]
        s.add(np.column_stack([v, zf(v[:, 0], v[:, 1])]), c, t)
    def strip(s, line, c, z0, z1):
        """vertical skirt along a line, visible from the right-hand side"""
        q = np.asarray(shapely.segmentize(line, CELL).coords)[:, :2]; n = len(q)
        v = np.concatenate([np.column_stack([q, z0(q[:, 0], q[:, 1])]), np.column_stack([q, z1(q[:, 0], q[:, 1])])]); i = np.arange(n - 1)
        s.add(v, c, np.concatenate([np.column_stack([i, i + 1, i + n]), np.column_stack([i + 1, i + n + 1, i + n])]))
    def out(s):
        if not s.n: return np.zeros((0, 3)), np.zeros(0, "u1"), np.zeros((0, 3), "i8")
        return np.concatenate(s.V), np.concatenate(s.C), np.concatenate(s.I)

def grid_cells(b):
    g = np.arange(0, TS, CELL); X, Y = np.meshgrid(b[0] + g, b[1] + g); return shapely.box(X.ravel(), Y.ravel(), X.ravel() + CELL, Y.ravel() + CELL)
def drape(m, geom, c, zf, cells, tree):
    for p in polys(geom):
        if p.area < .05: continue
        shapely.prepare(p); idx = tree.query(p, predicate="intersects"); full = shapely.contains_properly(p, cells[idx])
        for k in idx[full]: m.poly(cells[k], c, zf)
        if (~full).any():
            for q in shapely.intersection(cells[idx[~full]], p):
                for r in polys(q):
                    if r.area > .01: m.poly(r, c, zf)

def safe(op, a, b):
    """Overlay that retries on a 1 mm grid when GEOS cannot resolve nearly coincident edges."""
    try: return op(a, b)
    except shapely.errors.GEOSException: return op(shapely.make_valid(shapely.set_precision(a, .001)), shapely.make_valid(shapely.set_precision(b, .001)), grid_size=.001)
S = {}
def clip(key, box):
    T, G = S[key]; i = T.query(box, predicate="intersects")
    return shapely.unary_union(shapely.intersection(G[i], box)) if len(i) else shapely.Polygon()

def ribbon(m, p, d, n, L, w, c, zf, z=.02):
    """painted quad starting at p, along unit d, half-width w/2 along n"""
    k = max(1, int(math.ceil(L / 6))); t = np.linspace(0, L, k + 1); a = p + np.outer(t, d) - n * w / 2; b = p + np.outer(t, d) + n * w / 2
    v = np.concatenate([a, b]); v = np.column_stack([v, zf(v[:, 0], v[:, 1]) + z]); i = np.arange(k); q = k + 1
    m.add(v, c, np.concatenate([np.column_stack([i, i + 1, i + q]), np.column_stack([i + 1, i + q + 1, i + q])]) if d[0] * n[1] - d[1] * n[0] > 0 else np.concatenate([np.column_stack([i, i + q, i + 1]), np.column_stack([i + 1, i + q, i + q + 1])]))

_spots = {}
def deck_spots(k):
    """Surveyed points that belong to this deck. Points of roads above, below and beside it lie within metres of it, so keep the
    heaviest set in which every pair can be joined by a drivable grade (8 %); points on the deck itself count four times."""
    if k in _spots: return _spots[k]
    g = S["deck"][1][k]; st_, sp, sz = S["bspot"]; near = st_.query(g.buffer(12), predicate="intersects")
    if len(near) > 2:
        P, H = sp[near], sz[near]; w = np.where(shapely.distance(g, shapely.points(P)) < .5, 4.0, 1.0); D = np.hypot(P[:, None, 0] - P[None, :, 0], P[:, None, 1] - P[None, :, 1]); ok = np.abs(H[:, None] - H[None, :]) <= .08 * D + .9
        best, pick = -1, None
        for s0 in np.argsort(-(ok @ w))[:60]:
            c = ok[s0].copy(); c[s0] = True; got = np.zeros(len(near), bool); got[s0] = True; c[s0] = False
            while c.any():
                i = np.nonzero(c)[0]; j = i[np.argmax(w[i] * 1e4 + ok[np.ix_(i, i)] @ w[i])]; got[j] = True; c &= ok[j]; c[j] = False
            if (t := w[got].sum()) > best: best, pick = t, got
        near = near[pick]
    _spots[k] = near; return near

def streets(b, box, m, rng):
    """Lane lines, crosswalks, stop lines, lamps, signals and the traffic graph, from real centerlines."""
    lamps, sig, graph = [], [], []; T, G, P = S["center"]; rt, RG = S["road"]; it, IG = S["inter"]; st = S["signals"]
    for i in T.query(box, predicate="intersects"):
        p, line = P[i], G[i]
        mid = line.interpolate(.5, normalized=True)
        if not (b[0] <= mid.x < b[2] and b[1] <= mid.y < b[3]) or line.length < 8: continue
        j = it.query(line, predicate="intersects"); inter = shapely.unary_union(IG[j]) if len(j) else None
        segs = [q for q in shapely.get_parts(line.difference(inter) if inter is not None else line) if q.length > 6]
        lanes = int(float(p.get("number_travel_lanes") or 1)) or 1; park = int(float(p.get("number_park_lanes") or 0)); dr = p.get("trafdir"); typ = p["rw_type"]
        for s in segs:
            c = np.asarray(s.coords)[:, :2]; L = s.length; q = s.interpolate(.5, normalized=True); e = s.interpolate(min(L, L / 2 + 1)); d = np.array([e.x - q.x, e.y - q.y]); d /= np.linalg.norm(d) + 1e-9; n = np.array([-d[1], d[0]]); q = np.array([q.x, q.y])
            r = shapely.unary_union(RG[rt.query(shapely.Point(q).buffer(1), predicate="intersects")]); x = shapely.intersection(r, shapely.LineString([q - n * 30, q + n * 30]))
            x = [y for y in shapely.get_parts(x) if y.geom_type == "LineString" and y.distance(shapely.Point(q)) < 1]
            if not x: continue
            o = [(np.asarray(k) - q) @ n for k in x[0].coords]; lo, hi = min(o), max(o); W = hi - lo; off = (lo + hi) / 2
            if W < 3 or W > 45: continue
            graph.append(dict(p=[[round(float(v), 1) for v in k] for k in c], d=dr, l=lanes, k=park, w=round(W, 1), o=round(off, 1), t="P" if (p.get("full_street_name") or "") in ("WEST DR", "EAST DR", "CENTER DR", "TERRACE DR", "CENTRAL PARK GREAT HL") else typ, s=int(float(p.get("posted_speed") or 25)), n=p.get("full_street_name")))
            if typ not in "12": continue
            ln = c[-1] - c[0]; straight = np.linalg.norm(ln) > .985 * L
            ends = []
            if inter is not None:
                for at, dd in ((c[0], d), (c[-1], -d)):
                    if inter.distance(shapely.Point(at)) < .5: ends.append((at, dd))
            walk = 0
            if typ == "1" and straight:
                for at, dd in ends:
                    if L < 14: continue
                    nn = np.array([-dd[1], dd[0]]); sgn = 1 if dd @ d > 0 else -1; cen = at + nn * off * sgn; k = max(3, int((W - .8) / 1.22))
                    for f in np.arange(k) - (k - 1) / 2: ribbon(m, cen + dd * .5 + nn * f * 1.22, dd, nn, 3.2, .42, "white", Z)
                    walk = 4.0; into = dr == "TW" or (dr == "FT") == (sgn < 0)      # traffic here heads into the intersection
                    if into:
                        w = W - .6 if dr != "TW" else W / 2 - .4; sh = 0 if dr != "TW" else W / 4
                        ribbon(m, cen + dd * 5.0 - nn * (w / 2) + nn * sh, nn, dd, w, .5, "white", Z)
                        if len(st.query(shapely.Point(at).buffer(22), predicate="intersects")):
                            ray = shapely.LineString([at, at - dd * 60]).intersection(inter); far = max((k.length for k in shapely.get_parts(ray) if k.distance(shapely.Point(at)) < 1), default=12)
                            pos = cen - dd * (far + 1.0) + nn * (W / 2 + .7); sig.append((pos[0], pos[1], math.atan2(-dd[1], -dd[0]), min(W / 2, 6)))
            use = W - 2.4 * park; a0, a1 = walk + 2.2, L - walk - 2.2
            if straight and a1 - a0 > 8 and lanes > 1:
                for k in range(1, lanes):
                    f = lo + (2.4 if park else 0) + use * k / lanes; st0 = c[0] + n * f
                    if dr == "TW" and k == lanes // 2:
                        for g in (-.16, .16): ribbon(m, st0 + n * g + d * a0, d, n, a1 - a0, .11, "yellow", Z)
                    else:
                        for g in np.arange(a0, a1 - 3, 12.2): ribbon(m, st0 + d * g, d, n, 3.05, .13, "white", Z)
            elif straight and dr == "TW" and a1 - a0 > 8 and W > 9:
                for g in (-.16, .16): ribbon(m, c[0] + n * (off + g) + d * a0, d, n, a1 - a0, .11, "yellow", Z)
            if typ == "1" and L > 18:
                for side, f in ((1, hi + .55), (-1, lo - .55)):
                    if W < 11 and side < 0: continue
                    for g in np.arange(9 + (15 if side < 0 else 0), L - 7, 30.0):
                        z = s.interpolate(g); lamps.append((z.x + n[0] * f, z.y + n[1] * f, math.atan2(-n[1] * side, -n[0] * side)))
    return lamps, sig, graph

def outcrop(m, p, zf, top=None):
    """Schist outcrop: the mapped outline, domed and faulted. Outlines are real, heights are not surveyed."""
    from scipy.spatial import Delaunay
    e = p.boundary; x0, y0, x1, y1 = p.bounds; s = 1.2 if top else 1.3 if p.area < 1500 else 2.0; X, Y = np.meshgrid(np.arange(np.floor(x0 / s) * s, x1, s), np.arange(np.floor(y0 / s) * s, y1, s)); q = np.column_stack([X.ravel(), Y.ravel()]); q += np.sin(q[:, ::-1] * [12.9, 7.7]) * s * .3
    q = q[shapely.contains_xy(p, q)]; q = q[shapely.distance(e, shapely.points(q)) > s * .35] if len(q) else q; b = np.concatenate([shapely.get_coordinates(shapely.segmentize(r, s)) for r in (p.exterior, *p.interiors)]); q = np.unique(np.round(np.concatenate([b, q]), 3), axis=0)
    if len(q) < 4: return
    t = Delaunay(q).simplices; t = t[shapely.contains_xy(p.buffer(.01), q[t].mean(1))]; a = q[t]; cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); t = t[np.abs(cr) > 1e-4]; t[cr[np.abs(cr) > 1e-4] < 0] = t[cr[np.abs(cr) > 1e-4] < 0][:, ::-1]
    cliff = top; d = shapely.distance(e, shapely.points(q)); top = top or min(3.4, .9 + p.area ** .5 * .085); n = np.sin(q[:, 0] * .53 + 2 * np.sin(q[:, 1] * .31)) * np.sin(q[:, 1] * .47 + 1.3 * np.sin(q[:, 0] * .23)); ridge = 1 - np.abs(2 * np.mod((q[:, 0] * .52 + q[:, 1] * .85 + 1.5 * np.sin(q[:, 0] * .19)) / 8.5, 1) - 1) ; h = np.minimum(d * .75, top * (.62 + .3 * n)) * (.72 + .4 * ridge)
    if cliff: v = (q[:, 0] * .45 + q[:, 1] * .89 + 1.2 * np.sin(q[:, 0] * .31)) / 5.2; h = np.minimum(d * .6, .35 + 1.7 * np.mod(v, 1) ** .7 + .45 * np.abs(np.sin(q[:, 0] * .43 + np.floor(v) * 2.1)))
    m.add(np.column_stack([q, zf(q[:, 0], q[:, 1]) - .06 + np.where(d < .01, 0, np.maximum(h, .06))]), "rock", t)
    for r in (p.exterior, *p.interiors): m.strip(shapely.segmentize(shapely.LineString(r.coords), s), "rock", lambda x, y: zf(x, y) - 2.2, lambda x, y: zf(x, y) - .06)  # sides, so that no gap opens on a steep shore

def open_sea(b, land):  # the city's water map stops at the state line: wide areas the survey puts at sea level are water too
    if land.is_empty: return land
    gx, gy = np.meshgrid(b[0] + np.arange(-4, 69) * 8., b[1] + np.arange(-4, 69) * 8.); low = Z(gx.ravel(), gy.ravel()).reshape(gx.shape) < .25; c = low[:-1, :-1] & low[1:, :-1] & low[:-1, 1:] & low[1:, 1:]
    if not c.any(): return land
    g = shapely.union_all(shapely.box(gx[:-1, :-1][c], gy[:-1, :-1][c], gx[:-1, :-1][c] + 8, gy[:-1, :-1][c] + 8)); return safe(shapely.difference, land, g.buffer(-10, join_style="mitre").buffer(10, join_style="mitre"))

def tile(key):
    i, j = key; b = (i * TS, j * TS, (i + 1) * TS, (j + 1) * TS); box = shapely.box(*b); rng = np.random.default_rng(i * 1009 + j + 99999); m = Mesh()
    water = clip("water", box); pier = clip("pier", box); land = safe(shapely.union, open_sea(b, safe(shapely.difference, box, water)), pier); B = np.nonzero(S["bt"] == S["tid"].get(key, -1))[0]
    if land.area < 40 and not len(B) and clip("deck", box).area < 100: return None
    cells = grid_cells(b); tree = STRtree(cells); up = lambda x, y: Z(x, y) + .15
    road = safe(shapely.intersection, clip("road", box), land) if not land.is_empty else land
    left = safe(shapely.difference, land, road); parts = []
    lakes = clip("lake", box); left = safe(shapely.difference, left, lakes)
    if key == met.TILE:
        g = safe(shapely.intersection, met.plaza(), left); left = safe(shapely.difference, left, g); met.build(m, Z, drape, cells, tree, g); P0 = met.plaza(); up0 = up; up = lambda x, y: np.where(shapely.contains_xy(P0, x, y), met.ground(x, y, Z), up0(x, y))
    if key in library.TILES:
        g = safe(shapely.intersection, library.region(), left); left = safe(shapely.difference, left, g); library.build(m, box, drape, cells, tree, g); P1 = library.region(); up1 = up; up = lambda x, y: np.where(shapely.contains_xy(P1, x, y), np.where(library.frame(x, y)[1] < library.EDGE, library.TER, library.walk(x, y)), up1(x, y))
    if key in washington.TILES:
        g = safe(shapely.intersection, washington.region(), left); left = safe(shapely.difference, left, g); washington.build(m, box, drape, cells, tree, g, up)
    if key in wtc.TILES: left = safe(shapely.difference, left, wtc.region()); g = safe(shapely.intersection, wtc.rim(), left); left = safe(shapely.difference, left, g); drape(m, g, "granite", up, cells, tree)  # the memorial pools: src/wtc.js draws what is inside
    sub = subway.region(box); left = safe(shapely.difference, left, sub) if not sub.is_empty else left  # subway stairs: src/subway.js draws what is inside
    apr = shapely.intersection(subway.apron(box), left)
    if not apr.is_empty: left = safe(shapely.difference, left, apr); drape(m, apr, "sidewalk", up, cells, tree)
    left = hudson.cycle(m, box, left, drape, cells, tree, up, ribbon)
    if key == bethesda.TILE: left = safe(shapely.difference, left, bethesda.region())  # Bethesda Terrace: src/bethesda.js draws what is inside
    if key == belvedere.TILE: left = safe(shapely.difference, left, belvedere.footprint()); belvedere.build(m)  # the castle's deck and stairs
    if key == duffy.TILE: left = safe(shapely.difference, left, duffy.region()); duffy.build(m, up)
    if key == rock.TILE: left = safe(shapely.difference, left, rock.region()); g = safe(shapely.intersection, rock.paved(), left); left = safe(shapely.difference, left, g); drape(m, g, "plaza", up, cells, tree); rock.build(m, up)  # the skating rink's pit
    for k in ("rock", "pool", "track", "path", "court", "dirt", "bed", "sand", "grass"):
        g = clip(k, box)
        if k == "rock" and key == belvedere.TILE: v = belvedere.vista(); g = safe(shapely.union, g, shapely.difference(shapely.intersection(v.buffer(6), lakes.buffer(5)), lakes))  # Vista Rock runs down into Turtle Pond
        g = safe(shapely.intersection, g, left); parts.append((k, g)); left = safe(shapely.difference, left, g)
    left = hudson.ground(m, box, left, drape, cells, tree, up, ribbon, clip); pr = safe(shapely.intersection, pier, left); left = safe(shapely.difference, left, pr); sw = safe(shapely.intersection, clip("sidewalk", box), left); left = safe(shapely.difference, left, sw); hudson.undersides(m, box)
    drape(m, road, "road", Z, cells, tree)
    for q in polys(parts[0][1]): cast = key == belvedere.TILE and q.distance(belvedere.deck()) < 1; outcrop(m, q, belvedere.rockground(up) if cast else up, 1.5 if cast else None)
    for k, g in parts[1:] + [("pier", pr), ("sidewalk", sw), *wtc.paving(left)]: drape(m, g, k, up, cells, tree)
    inner = box.buffer(-.01)
    for p in polys(road):
        for r in (p.exterior, *p.interiors):
            r = shapely.LineString(r.coords[::-1]) if (r.is_ccw) else shapely.LineString(r.coords)
            # exterior reversed to cw / holes to ccw so curbs face the roadway
            if r.length: 
                for l in shapely.get_parts(shapely.intersection(r, inner)):
                    if l.geom_type == "LineString" and l.length > .05: m.strip(l, "curb", Z, up)
    for p in polys(land):
        for r in (p.exterior, *p.interiors):
            r = shapely.LineString(r.coords if r.is_ccw else r.coords[::-1])
            for l in shapely.get_parts(shapely.intersection(r, inner)):
                if l.geom_type == "LineString" and l.length > .05 and not hudson.edges(m, l, up): m.strip(l, "bulkhead", lambda x, y: np.full(len(x), -4.0), up)
    for p in polys(lakes):
        q = np.asarray(p.exterior.coords); lv = float(np.percentile(Z(q[:, 0], q[:, 1]), 20)) - .1; m.poly(p, "lake", lambda x, y: np.full(len(x), lv))
    # elevated roadways: surveyed bridge elevation points
    T, G = S["deck"]
    for k in T.query(box, predicate="intersects"):
        g = G[k]; st_, sp, sz = S["bspot"]; near = deck_spots(k)
        if not len(near): continue
        P, H = sp[near], sz[near]
        def zd(x, y, P=P, H=H):
            D = (np.asarray(x)[:, None] - P[None, :, 0]) ** 2 + (np.asarray(y)[:, None] - P[None, :, 1]) ** 2; w = 1 / (D + 60) ** 1.5; h = (w * H).sum(1) / w.sum(1); return np.maximum(h, Z(x, y) + .03)
        c = shapely.intersection(g, box); drape(m, c, "road" if k < S["walks0"] else "sidewalk", zd, cells, tree); ends = shapely.union_all([shapely.boundary(bridges.zone(v)) for v in bridges.BR.values()]).buffer(.3)
        for p in polys(c):
            for r in (p.exterior, *p.interiors):
                l0 = shapely.difference(shapely.LineString(r.coords), ends); sets = [(l0, 1.5, .9)]
                if shapely.intersects(l0, terminal.ZONE):  # round Grand Central the model brings its own edges: no parapet between adjoining pieces, only a low rim elsewhere
                    more = [G[o] for o in T.query(g.buffer(1), predicate="intersects") if o != k and len(deck_spots(o))]; sets = [(shapely.difference(l0, terminal.ZONE), 1.5, .9), (shapely.difference(shapely.intersection(l0, terminal.ZONE), shapely.union_all(more).buffer(.4)), .5, .1)]
                for l, lo, hi in ((l, lo, hi) for q, lo, hi in sets for l in shapely.get_parts(shapely.intersection(q, inner))):
                    if l.geom_type == "LineString" and l.length > .05:
                        m.strip(l, "deck", lambda x, y: np.maximum(zd(x, y) - lo, Z(x, y) - .2), lambda x, y: zd(x, y) + hi); m.strip(shapely.reverse(l), "deck", zd, lambda x, y: zd(x, y) + hi)
    lamps, sig, graph = streets(b, box, m, rng); lamps = np.array(lamps, "f8"); lamps = lamps[subway.clear(lamps)] if len(lamps) else lamps
    V, C, I = m.out(); Q = S["trees"]; k = (Q[:, 0] >= b[0]) & (Q[:, 0] < b[2]) & (Q[:, 1] >= b[1]) & (Q[:, 1] < b[3]); tr = Q[k]
    if key in washington.TILES: tr = tr[~shapely.contains_xy(shapely.union(washington.solid().buffer(2.5), washington.world(shapely.box(-13, -24, 13, 13))), tr[:, 0], tr[:, 1])]  # the canopy height map takes the arch itself for a tree
    tr = tr[~hudson.craft(tr)]; tr = np.vstack([tr, hudson.trees(tr, b)]); tw = wtc.trees(Q, b); tr = np.vstack([tr, tw[:, :5]])
    if key == met.TILE:
        so = np.stack(met.frame(tr[:, 0], tr[:, 1]), 1); on = (np.abs(so[:, 0]) < 160) & (so[:, 1] > 20) & (so[:, 1] < 31); tr = tr.copy(); tr[on, :2] -= 1.6 * met.W  # the mapped rows sit about 1.6 m too far out: one of them would stand on the roadway
        tr = np.vstack([tr, met.trees()])
    tr = tr[subway.clear(tr, .3)]
    if key == bethesda.TILE: q = bethesda.region().buffer(1.2); tr = tr[~shapely.contains_xy(q, tr[:, 0], tr[:, 1])]; lamps = lamps[~shapely.contains_xy(q, lamps[:, 0], lamps[:, 1])]
    if key == rock.TILE: q = rock.solid(); tr = tr[~shapely.contains_xy(q, tr[:, 0], tr[:, 1])]; tr = np.vstack([tr, rock.trees()]); lamps = lamps[~shapely.contains_xy(q, lamps[:, 0], lamps[:, 1])]
    def lift(a): 
        a = np.array(a, "f8").reshape(len(a), -1) if len(a) else np.zeros((0, 4)); return np.column_stack([a[:, :2], up(a[:, 0], a[:, 1]) if len(a) else np.zeros(0), a[:, 2:]])
    tr = lift(tr); on = np.flatnonzero(tw[:, 5] > 0); tr[len(tr) - len(tw) + on, 2] = tw[on, 5]
    np.savez(WORK / "tiles" / f"{i}_{j}.npz", gV=V, gC=C, gI=I, trees=tr, lamps=lift(lamps), sig=lift(sig), b=B)
    (WORK / "tiles" / f"{i}_{j}.json").write_text(json.dumps(graph, separators=(",", ":")))
    return key, len(V), len(I), len(tr), len(lamps), len(sig)

def park_trees(parks, street):
    """The street tree census stops at the park wall. Inside parks, trees stand at the crown peaks of the measured canopy height map."""
    import rasterio, rasterio.features
    from rasterio.warp import reproject, Resampling
    from rasterio.transform import from_origin
    from scipy import ndimage as nd_
    from scipy.spatial import cKDTree
    with rasterio.open(RAW / "canopy.tif") as r:
        x0, y1, W, H = -6000, 15500, 13500, 23500; tr = from_origin(x0 + OX, y1 + OY, 1, 1); a = np.zeros((H, W), "f4")
        reproject(r.read(1).astype("f4"), a, src_transform=r.transform, src_crs=r.crs, dst_transform=tr, dst_crs=CRS, resampling=Resampling.bilinear)
    tl = from_origin(x0, y1, 1, 1); ras = lambda g: rasterio.features.rasterize(((q, 1) for q in g), (H, W), transform=tl, dtype="u1").astype(bool)
    ok = ras(parks) & ~ras([q for k in ("road", "court", "dirt", "pool", "track", "lake", "water", "path") for q in S[k][1]])
    fp = [json.loads(l) for l in __import__("gzip").open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8")]; ok &= ~ras([q for q in local(shapely.from_geojson([json.dumps(f["geometry"]) for f in fp if f["geometry"] and str(f["properties"]["bin"])[0] == "1"]))])
    s = nd_.gaussian_filter(a, .8); q = 6; h6, w6 = H // q, W // q; B = np.where(ok, s, 0)[:h6 * q, :w6 * q].reshape(h6, q, w6, q).transpose(0, 2, 1, 3).reshape(h6, w6, -1); m = B.argmax(2); v = B.max(2); u = np.argwhere(v > 3); o = u[np.argsort(-v[u[:, 0], u[:, 1]])]
    # closed canopy has no separate peaks: take the tallest free pixel of every 6 m cell, tallest first, and keep crowns 4.5 m apart
    r_, c_ = o[:, 0] * q + m[o[:, 0], o[:, 1]] // q, o[:, 1] * q + m[o[:, 0], o[:, 1]] % q; tr_ = cKDTree(np.column_stack([r_, c_])); keep = np.ones(len(o), bool)
    for i in range(len(o)):
        if keep[i]:
            for j in tr_.query_ball_point((r_[i], c_[i]), 4.5):
                if j > i: keep[j] = False
    r_, c_ = r_[keep], c_[keep]
    # (s == nd_.maximum_filter(s, footprint=np.hypot(*np.mgrid[-3:4, -3:4]) <= 3.2)) & (s > 2.6) & ok
    P = np.column_stack([x0 + c_ + .5, y1 - r_ - .5]); h = np.minimum(nd_.maximum_filter(a, 3)[r_, c_] * 1.12, 27); far = cKDTree(street).query(P)[0] > 4.5; P, h = P[far], h[far]
    g = np.random.default_rng(5).choice([0, 1, 1, 1, 3, 2, 4], len(P), p=[.2, .2, .2, .15, .12, .08, .05]); print("park trees", len(P), "median height", np.median(h).round(1), flush=True)
    return np.column_stack([P, h * 1.6, g, h])
def setup():
    (WORK / "hudson.pkl").unlink(missing_ok=True)  # written by hudson.prepare() below: never start from an older one
    global S; S = {}; codes = lambda P, k, v: np.array([str(p.get(k)) in v for p in P])
    def reg(n, g): g = np.array([x for x in g if not x.is_empty], object); S[n] = (STRtree(g), g)
    g, P = load("roadbed"); c = np.array([p["sub_code"] for p in P]); sp = np.array([(*f["geometry"]["coordinates"][:2], float(f["properties"]["elevation"]) * FT) for f in nd("spots") if f["properties"]["sub_code"] == "300020"]); x, y = to_m.transform(sp[:, 0], sp[:, 1]); xy = np.column_stack([x - OX, y - OY]); S["bspot"] = (STRtree(shapely.points(xy)), xy, sp[:, 2])
    # a roadbed whose surveyed bridge points stand well above the terrain is a bridge deck, not a street on the ground
    lift = sp[:, 2] - Z(xy[:, 0], xy[:, 1]); hi = np.zeros(len(g), bool)
    for i in np.nonzero(c == "350000")[0]:
        k = S["bspot"][0].query(g[i], predicate="intersects"); hi[i] = len(k) > 1 and (np.median(lift[k]) > 4 or P[i]["source_id"] == terminal.VIADUCT)  # half of the Park Avenue Viaduct is a ramp on solid ground
    wa = [q for f in nd("hydro") if f["properties"]["feat_code"] in ("2620", "2660") for q in polys(local(shapely.from_geojson(json.dumps(f["geometry"]))))]; wt = STRtree(wa)
    for i in np.nonzero((c == "350000") & ~hi)[0]: hi[i] = sum(shapely.intersection(shapely.make_valid(g[i]), wa[j]).area for j in wt.query(g[i], predicate="intersects")) > 400  # no street runs on the water
    g = bridges.cut(g)
    print("elevated roadbeds", hi.sum(), flush=True); reg("road", g[np.isin(c, ["350000", "350010"]) & ~hi]); reg("inter", g[c == "350010"]); dk = g[(c == "350020") | hi]
    g, P = load("sidewalk"); g, on = bridges.cut(g, True); reg("sidewalk", g[~on]); reg("deck", np.r_[dk, g[on]]); S["walks0"] = sum(not x.is_empty for x in dk)  # what is left of a bridge's own walkway is raised as well
    g, P = load("parks"); c = np.array([p["sub_code"] for p in P]); land = np.isin(c, ["498000", "498500", "495000"]); PK = g[land]; paved = np.array([p.get("landuse") == "Triangle/Plaza" for p in P]); OS = json.loads((RAW / "park_osm.json").read_text())
    def areas(*K): return [q for k, t, a in OS if k in K for r in a for q in polys(shapely.make_valid(local(shapely.Polygon(r[0], [h for h in r[1:] if len(h) > 3]))))]
    hyd, HP = load("hydrostruct"); hp = [q for q, p in zip(hyd, HP) if p["feat_code"] == "2800"]; wat, WP = load("hydro"); PIERS = hudson.prepare(raw_z, hp, [q for q, p in zip(wat, WP) if p["feat_code"] in ("2620", "2660")]); REG = hudson.state()["region"]
    lawns = [shapely.difference(q, REG) if shapely.intersects(q, REG) else q for q in g[land & ~paved]]  # along the Hudson only what the map shows as lawn is lawn: the rest of those parks is paved
    reg("grass", np.array([*lawns, *areas("area:landuse=grass", "area:leisure=garden", "area:natural=scrub", "area:natural=shrubbery")], object)); reg("bed", areas("area:landuse=flowerbed")); reg("sand", areas("area:natural=sand", "area:natural=beach")); reg("rock", areas("area:natural=bare_rock"))
    reg("court", g[np.isin(c, ["491000", "491010", "491020", "491030", "491040", "491050", "491060", "491070"])]); reg("dirt", g[np.isin(c, ["490000", "490010", "490020"])]); reg("pool", g[c == "496000"]); reg("track", g[c == "497000"])
    g, P = load("hydro"); c = np.array([p["feat_code"] for p in P]); big = np.isin(c, ["2620", "2660"]); reg("water", np.array([*g[big], hudson.state()["moat"]], object)); reg("lake", g[~big & (c != "2650")])
    reg("pier", PIERS)
    E = json.load(open(RAW / "osm_street.json", encoding="utf8"))["elements"]; T = STRtree(PK); paths, sg = [], []
    for e in E:
        t = e.get("tags", {})
        if e["type"] == "node" and t.get("highway") == "traffic_signals": sg.append((e["lon"], e["lat"]))
        if e["type"] == "way" and t.get("highway") in ("footway", "path", "cycleway") and len(e["geometry"]) > 1 and t.get("tunnel") != "yes": paths.append(shapely.LineString([(p["lon"], p["lat"]) for p in e["geometry"]]))
    paths = local(np.array(paths, object)); hit = np.unique(T.query(paths, predicate="intersects")[0]); reg("path", bridges.cut(shapely.buffer(paths[hit], 1.6, cap_style="flat", quad_segs=2)))
    S["signals"] = STRtree(local(shapely.points(np.array(sg))))
    g, P = load("centerline"); k = [i for i, p in enumerate(P) if p["rw_type"] in ("1", "2", "3", "9") and p.get("trafdir") in ("FT", "TF", "TW") and p.get("status") == "2"]
    L = [(q, P[i]) for i in k for q in shapely.get_parts(shapely.line_merge(g[i]))]; G = np.array([a for a, _ in L], object); S["center"] = (STRtree(G), G, [b for _, b in L])
    GEN = [("Platanus", 0), ("Quercus", 1), ("Ulmus", 1), ("Ginkgo", 2), ("Pyrus", 2), ("Gleditsia", 3), ("Pinus", 4), ("Picea", 4), ("Acer", 0), ("Prunus", 2)]; Q = []
    for r in nd("treepoints"):
        c = r["location"]["coordinates"]; s = r.get("genusspecies") or ""; Q.append((c[0], c[1], min(60, float(r.get("dbh") or 6)), next((v for a, v in GEN if s.startswith(a)), 1)))
    Q = np.array(Q); x, y = to_m.transform(Q[:, 0], Q[:, 1]); Q[:, 0], Q[:, 1] = x - OX, y - OY; lt = local(shapely.points(np.array([a for k, t, a in OS if k == "natural=tree"]))); lt = shapely.get_coordinates(lt); S["trees"] = np.vstack([np.column_stack([lt, np.full(len(lt), 14.0), np.arange(len(lt)) % 3, np.full(len(lt), 9.0) + np.arange(len(lt)) * 7 % 5]), np.column_stack([Q, np.zeros(len(Q))]), park_trees(PK, Q[:, :2])])
    A = json.loads((WORK / "buildings.json").read_text()); ti = np.array([(int(a["x"] // TS), int(a["n"] // TS)) for a in A]); keys = sorted(set(map(tuple, ti.tolist()))); S["tid"] = {k: n for n, k in enumerate(keys)}; S["bt"] = np.array([S["tid"][tuple(k)] for k in ti.tolist()])
    return keys
def init(p):
    global S; import pickle; S = pickle.load(open(p, "rb"))

if __name__ == "__main__" and sys.argv[1:2] == ["only"]:  # rebuild single tiles from the saved state: only 3,6
    init(WORK / "tiles_state.pkl"); [print(tile(tuple(map(int, a.split(","))))) for a in sys.argv[2:]]
elif __name__ == "__main__":
    import pickle; t0 = time.time(); (WORK / "tiles").mkdir(exist_ok=True); keys = setup(); print("setup", round(time.time() - t0, 1), flush=True)
    M = set(keys) | {(i + a, j + b) for i, j in keys for a in (-1, 0, 1) for b in (-1, 0, 1)}
    if len(sys.argv) > 1: lo = [int(v) for v in sys.argv[1].split(",")]; M = {k for k in M if lo[0] <= k[0] <= lo[2] and lo[1] <= k[1] <= lo[3]}
    p = WORK / "tiles_state.pkl"; pickle.dump(S, open(p, "wb"), 5); n = []; import subprocess; subprocess.run([sys.executable, str(Path(__file__).with_name("subway.py"))], check=True)  # the openings of the subway stairs, before any pavement is cut
    with cf.ProcessPoolExecutor(10, initializer=init, initargs=(p,)) as ex:
        fs = {ex.submit(tile, k): k for k in sorted(M)}
        for f in cf.as_completed(fs):
            r = f.result()
            if r: n.append(r)
    near = {(i + a, j + b) for i, j in S["tid"] for a in (-1, 0, 1) for b in (-1, 0, 1)}
    n = [r for r in n if r[0] in near and (r[0] in S["tid"] or r[4] or r[3] or clip("deck", shapely.box(r[0][0] * TS, r[0][1] * TS, (r[0][0] + 1) * TS, (r[0][1] + 1) * TS)).area > 100 or shapely.intersection(hudson.state()["fixed"], shapely.box(r[0][0] * TS, r[0][1] * TS, (r[0][0] + 1) * TS, (r[0][1] + 1) * TS)).area > 60)]  # a tile may hold nothing but the end of a pier
    (WORK / "tiles.json").write_text(json.dumps([r[0] for r in n])); a = np.array([r[1:] for r in n])
    print("tiles", len(n), "ground verts/tris/trees/lamps/signals", a.sum(0), "max", a.max(0), round(time.time() - t0, 1), "s")
