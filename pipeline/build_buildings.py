"""Compile Manhattan buildings: 2014 3D model + current footprints + PLUTO -> per-building meshes.
Output: data/work/buildings.npz (vertex/index soup sorted by building) and buildings.json (attributes)."""
import concurrent.futures as cf, glob, gzip, json, math, sys, time
import numpy as np, pyogrio, shapely, mapbox_earcut as earcut
import yards
from pyproj import Transformer
from config import RAW, WORK, CRS, OX, OY, FT

ISLANDS_ONLY_CODES = {"2110"}          # skybridges stay as geometry but carry no windows grid
def nd(name):
    with gzip.open(RAW / f"{name}.ndjson.gz", "rt", encoding="utf8") as f:
        for l in f: yield json.loads(l)
def num(v, d=0.0):
    try: return float(v)
    except (TypeError, ValueError): return d

# ---------- facade style from real attributes ----------
STYLES = ["brownstone","tenement","prewar","castiron","curtain","postwar","deco","glassres","civic","industrial","park432","empire","chrysler"]
def style_of(cls, use, year, floors, h, hist):
    c = (cls or " ")[0]; year = year or 1925; H = (hist or "").lower()
    if c in "WYMPQH" and year < 1950 and c != "H" or c in "J": return "civic"
    if ("soho" in H or "tribeca" in H or "noho" in H or "ladies" in H) and year < 1905 and floors <= 9: return "castiron"
    if c in "EFGL" and year < 1960 and floors <= 14: return "castiron" if c == "L" and year < 1900 else "industrial"
    if year >= 1990: return ("curtain" if c in "OKHLRIW" and (use in ("5","4","8") or c in "OH") else "glassres") if floors > 7 else ("glassres" if year >= 2005 else "postwar")
    if year >= 1955: return "curtain" if c in "OKH" and floors > 7 else "postwar"
    if year >= 1925 and floors >= 20: return "deco"
    if floors >= 7: return "prewar"
    if c in "ABS" and year <= 1920 and floors <= 5 and h < 21: return "brownstone"
    return "tenement"
def rowhouse(o, year, floors):
    """One-family houses built in rows, 4 to 7 m wide, whatever they are used for today: most were later cut up into flats, so the tax class calls them apartments. Tenements stand on 25 ft (7.6 m) lots."""
    c = o["cls"] or " "
    if not (year and 1820 < year <= 1920 and 2.5 <= floors <= 5.5 and o["h"] < 23) or c[0] not in "ABCSRN" or c[:2] == "C8": return False
    r = shapely.minimum_rotated_rectangle(o["g"]); q = shapely.get_coordinates(r); w = min(np.hypot(*(q[1] - q[0])), np.hypot(*(q[2] - q[1]))) if len(q) > 3 else 0
    return w >= 3.8 and (w < 7.15 or (w < 8.2 and floors <= 4.5 and c[:2] not in ("C4", "C7")) or (c[0] in "AB" and w < 12))
FLOOR_H = dict(brownstone=3.5,tenement=3.2,prewar=3.35,castiron=4.2,curtain=3.95,postwar=2.95,deco=3.6,glassres=3.2,civic=4.6,industrial=3.9,park432=4.7,empire=3.7,chrysler=3.7)

OVR = json.loads((__import__('pathlib').Path(__file__).parent / 'overrides.json').read_text())
def load_tables():
    pl = {}
    for r in nd("pluto"): pl[str(int(float(r["bbl"])))] = r
    lots = {}
    tr = Transformer.from_crs("EPSG:4326", CRS, always_xy=True); out = []
    for f in nd("footprints"):
        p = f["properties"]; b = p.get("bin") or ""
        if not b.startswith("1") or not f["geometry"]: continue
        g = shapely.make_valid(shapely.geometry.shape(f["geometry"]))
        g = shapely.transform(g, lambda c: np.column_stack(tr.transform(c[:,0], c[:,1])) - (OX, OY))
        g = shapely.MultiPolygon([q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > 2]) if g.geom_type != "Polygon" else g
        if g.is_empty: continue
        bbl = str(p.get("mappluto_bbl") or p.get("base_bbl") or ""); lots[bbl] = lots.get(bbl, 0) + 1
        out.append(dict(id=int(p["doitt_id"]), bin=int(b), bbl=bbl, g=g, h=num(p.get("height_roof")) * FT, base=num(p.get("ground_elevation")) * FT,
                        year=int(num(p.get("construction_year"))), code=p.get("feature_code")))
    for o in out:
        r = pl.get(o["bbl"], {}); solo = lots[o["bbl"]] == 1; est = 0
        y = o["year"] or int(num(r.get("yearbuilt"))); fl = num(r.get("numfloors"))
        o["cls"], o["use"], o["addr"] = r.get("bldgclass", ""), r.get("landuse", ""), r.get("address", "")
        o["year"] = y; est |= (0 if y else 1)
        if o["h"] <= 0: o["h"] = 4.0; est |= 2
        st = style_of(o["cls"], o["use"], y, fl if fl else o["h"] / 3.5, o["h"], r.get("histdist"))
        if st in ("brownstone", "tenement"): st = "brownstone" if rowhouse(o, y, fl if fl else o["h"] / 3.5) else "tenement"
        # PLUTO floors describe the lot's tallest building: accept only when the storey height is plausible
        fh = o["h"] / fl if fl >= 1 else 0
        if not (2.5 <= fh <= 7.5) : fl = max(1, round(o["h"] / FLOOR_H[st])); est |= 4
        o["floors"], o["style"], o["est"] = float(fl), STYLES.index(st), est
        o["retail"] = int(num(r.get("retailarea")) > 0 or o["cls"][:1] in ("K",) or o["cls"][:2] in ("S1","S2","S3","S4","S5","S9","C7","D6","D7","RM"))
        ov = OVR.get(str(o["bin"]))
        if ov: o["year"], o["floors"], o["style"], o["addr"] = ov["year"], float(ov["floors"]), STYLES.index(ov["style"]), ov["addr"]
    return out

def osm_parts():
    """OSM building:part volumes (ODbL), used only for towers newer than the 2014 survey."""
    tr = Transformer.from_crs("EPSG:4326", CRS, always_xy=True); G, H = [], []
    m = lambda v: num(str(v).replace("m", "").split(";")[0].strip(), -1)
    for q in json.load(open(RAW / "osm_parts.json", encoding="utf8"))["elements"]:
        t = q.get("tags", {}); h = m(t.get("height", -1))
        if h <= 0: continue
        if q["type"] == "way": rs, hs = [q.get("geometry") or []], []
        else: rs = [x["geometry"] for x in q["members"] if x.get("role") == "outer" and x.get("geometry")]; hs = [x["geometry"] for x in q["members"] if x.get("role") == "inner" and x.get("geometry")]
        f = lambda r: np.column_stack(tr.transform([p["lon"] for p in r], [p["lat"] for p in r])) - (OX, OY)
        P = [shapely.Polygon(f(r)).buffer(0) for r in rs if len(r) > 3]
        if not P: continue
        g = shapely.unary_union(P)
        for r in hs:
            if len(r) > 3: g = g.difference(shapely.Polygon(f(r)).buffer(0))
        sh = t.get("roof:shape"); rh = m(t.get("roof:height", -1)); sh = sh if rh > 0 and sh in ("skillion", "pyramidal") else None
        if g.area > 4: G.append(g); H.append((max(0, m(t.get("min_height", 0))), h, sh, min(rh, h), num(t.get("roof:direction"), None)))
    return G, H

# ---------- geometry ----------
def tri(ring2):
    return earcut.triangulate_float64(ring2, np.array([len(ring2)], np.uint32)).reshape(-1, 3)
def newell(c):
    d = np.roll(c, -1, 0); n = np.array([((c[:,1]-d[:,1])*(c[:,2]+d[:,2])).sum(), ((c[:,2]-d[:,2])*(c[:,0]+d[:,0])).sum(), ((c[:,0]-d[:,0])*(c[:,1]+d[:,1])).sum()])
    l = np.linalg.norm(n); return (n / l, l / 2) if l > 1e-9 else (None, 0)

def extrude(g, y0, y1):
    """Footprint polygon -> list of (coords xyz(z up), n, is_roof, holes)"""
    out = []
    for poly in shapely.get_parts(g):
        poly = shapely.geometry.polygon.orient(shapely.simplify(poly, 0.15), 1.0)
        if poly.is_empty: continue
        rings = [np.asarray(poly.exterior.coords)[:-1, :2]] + [np.asarray(r.coords)[:-1, :2] for r in poly.interiors]
        v = np.concatenate(rings); ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        t = earcut.triangulate_float64(v, ends).reshape(-1, 3)
        out.append((np.column_stack([v, np.full(len(v), y1)]), np.array([0, 0, 1.0]), t))
        for r in rings:
            for a, b in zip(r, np.roll(r, -1, 0)):
                d = b - a; L = math.hypot(*d)
                if L < 0.05: continue
                out.append((np.array([[*a, y0], [*b, y0], [*b, y1], [*a, y1]]), np.array([d[1] / L, -d[0] / L, 0]), np.array([[0, 1, 2], [0, 2, 3]])))
    return out

def extrude_part(g, y0, y1, sh, rh, dr, zfloor):
    """Extrusion with a sloped (skillion) or pyramidal top; steep skillions are the tapering glass faces of modern towers."""
    if not sh: return extrude(g, y0, y1)
    out = []
    for poly in shapely.get_parts(g):
        if poly.geom_type != "Polygon": continue
        r = np.asarray(shapely.geometry.polygon.orient(poly, 1.0).exterior.coords)[:-1, :2]; n = len(r); c = r.mean(0)
        if sh == "pyramidal":
            zt = np.full(n, y1 - rh)
            for i in range(n):
                q = np.array([[*r[i], y1 - rh], [*r[(i + 1) % n], y1 - rh], [*c, y1]]); nn, ar = newell(q)
                if ar > 0: out.append((q, nn if nn[2] >= 0 else -nn, np.array([[0, 1, 2]])))
        else:
            if dr is None:
                e = np.roll(r, -1, 0) - r; k = np.argmax(np.hypot(*e.T)); d = np.array([e[k][1], -e[k][0]])
            else: d = np.array([math.sin(math.radians(dr)), math.cos(math.radians(dr))])
            d = d / np.linalg.norm(d); t = r @ d; t = (t - t.min()) / (np.ptp(t) or 1); zt = np.maximum(y1 - rh * t, max(zfloor, y0))
            q = np.column_stack([r, zt]); nn, ar = newell(q)
            if nn is not None: out.append((q, nn if nn[2] >= 0 else -nn, tri(r)))
        for i in range(n):
            j = (i + 1) % n; d2 = r[j] - r[i]; L = math.hypot(*d2)
            if L < .05: continue
            q = np.array([[*r[i], y0], [*r[j], y0], [*r[j], zt[j]], [*r[i], zt[i]]]); out.append((q, np.array([d2[1] / L, -d2[0] / L, 0]), np.array([[0, 1, 2], [0, 2, 3]])))
    # every triangle faces the way its normal says: an inside-out face is drawn black
    for q, nn, t in out:
        t = np.asarray(t); w = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]]) @ nn < 0; t[w] = t[w][:, ::-1]
    # a tall face leaning less than about 17 degrees is a glass front, not a roof: the city tells them apart by the normal (.12)
    lean = lambda q, nn: np.append(nn[:2] / np.linalg.norm(nn[:2]) * .9939, .11) if .11 < nn[2] < .30 and np.ptp(q[:, 2]) > 25 else nn
    out = [(q, lean(q, nn), t) for q, nn, t in out]
    out = [(q, nn, t) for q, nn, t in out if np.ptp(q[:, 2]) > .02 or abs(nn[2]) > .5]
    return out

def model_faces(G, g):
    """Multipatch -> outward oriented faces. Bottom faces are dropped."""
    out = []; zmin = shapely.get_coordinates(G, include_z=True)[:, 2].min()
    for p in shapely.get_parts(G):
        c = shapely.get_coordinates(shapely.get_exterior_ring(p), include_z=True)[:-1]
        if len(c) < 3: continue
        n, area = newell(c)
        if n is None or area < 0.02: continue
        if abs(n[2]) > 0.12:
            if c[:, 2].max() < zmin + 0.3: continue
            if n[2] < 0: c, n = c[::-1], -n
            t = tri(c[:, :2]) if len(c) > 3 else np.array([[0, 1, 2]])
        else:
            u = np.array([-n[1], n[0]]); u /= (np.linalg.norm(u) or 1)
            q = np.column_stack([c[:, :2] @ u, c[:, 2]])
            t = tri(q) if len(c) > 3 else np.array([[0, 1, 2]])
        if len(t): out.append((c, n, t))
    return out

_S = {}
def init(state): 
    _S.update(state); _S["tree"] = shapely.STRtree(_S["geoms"])

def orient_walls(faces, g):
    """The survey model is not consistently wound; test each wall against roof coverage just inside / outside."""
    roofs = [shapely.Polygon(c[:, :2]) for c, n, t in faces if n[2] > 0.12 and len(c) > 2]
    zr = [c[:, 2].max() for c, n, t in faces if n[2] > 0.12 and len(c) > 2]
    if not roofs: return faces
    tree = shapely.STRtree(roofs); W = [i for i, f in enumerate(faces) if abs(f[1][2]) <= 0.12]
    if not W: return faces
    mid = np.array([faces[i][0][:, :2].min(0) / 2 + faces[i][0][:, :2].max(0) / 2 for i in W]); zt = np.array([faces[i][0][:, 2].max() for i in W])
    N = np.array([faces[i][1][:2] for i in W]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    def cover(P):
        h = np.full(len(P), -1e9); a, b = tree.query(shapely.points(P), predicate="intersects"); np.maximum.at(h, a, np.array(zr)[b]) if len(a) else None; return h
    f, k = cover(mid + N * 0.25), cover(mid - N * 0.25)
    for j, i in enumerate(W):
        if f[j] >= zt[j] - 0.3 and k[j] < zt[j] - 0.3:
            c, n, t = faces[i]; faces[i] = (c, -n, t)
    return faces

PROPS = ["tank", "hvac", "ac", "vent", "bulkhead"]
def rooftop(o, F, flat, par, st, k):
    """Rule-based roof equipment placed only on real, open, flat roof planes (types by age, floors, style)."""
    rng = np.random.default_rng(o.get("bin", k)); R = sorted(((shapely.Polygon(F[i][0][:, :2]), F[i][0][0, 2]) for i in flat if len(F[i][0]) > 3), key=lambda r: -r[1]); out = []
    R = [(p.buffer(0), z) for p, z in R]; tank = o["floors"] >= 6 and o["floors"] <= 45 and 0 < o["year"] < 1968
    for j, (p, z) in enumerate(R):
        if p.area < 40 or z - o["base"] < 6: continue
        free = p.buffer(-1.6)
        for q, zz in R[:j]:
            if zz > z + .5 and q.intersects(free): free = free.difference(q.buffer(1.2))
        if free.is_empty or free.area < 12: continue
        x0, y0, x1, y1 = free.bounds; want = []
        if tank and p.area > 60: want.append(0); tank = False
        big = o["floors"] >= 7 or p.area > 900
        if big: want += [1] * int(min(6, p.area / 260))
        want += [2] * int(min(7, p.area / 120)) + [3] * int(min(6, p.area / 90))
        b = o.get("ang", 0.0); placed = []
        for t in want:
            r = (2.4, 2.6, 1.0, .4)[t]
            for _ in range(8):
                x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
                if shapely.contains_xy(free, x, y) and all(math.hypot(x - a, y - c) > r + d + .5 for a, c, d in placed):
                    placed.append((x, y, r)); out.append((t, x, y, z - par, b + (rng.integers(4) * math.pi / 2), rng.uniform(.85, 1.2))); break
        if len(out) > 40: break
    return out

_R = {}
def roof_near(y, p):
    """Height of building y's own roof surface at point p (falls back to its top when there is no survey model)."""
    q = _S["meta"][y]; top = q["base"] + q["h"]
    if y not in _R:
        T, z = [], []
        if q.get("wkb") is not None:
            for c, n, t in model_faces(shapely.from_wkb(q["wkb"]), _S["geoms"][y]):
                if n[2] > .12 and len(c) > 2: T.append(shapely.Polygon(c[:, :2]).buffer(0)); z.append(c[:, 2].mean())
        if len(_R) > 400: _R.pop(next(iter(_R)))
        _R[y] = (shapely.STRtree(T), np.array(z)) if T else None
    if _R[y] is None: return top
    i = _R[y][0].query(p.buffer(.6), predicate="intersects"); return float(_R[y][1][i].min()) if len(i) else top
def compile_one(k):
    o = _S["meta"][k]; g = _S["geoms"][k]; wkb = o.get("wkb"); base, top = o["base"], o["base"] + o["h"]; src = 0
    if wkb is not None:
        F = model_faces(shapely.from_wkb(wkb), g)
        if F:
            F = orient_walls(F, g); src = 1; base = min(f[0][:, 2].min() for f in F)
    if not src and o.get("parts"):
        F = [f for pg, a, b, sh, rh, dr, zf in o["parts"] for f in extrude_part(pg, base + a - (1.0 if a < 1 else 0), base + b, sh, rh, dr, base + zf)]; src = 2
    if not src: F = extrude(g, base - 1.0, top)
    # shared U axis for coplanar, touching wall pieces so window bays line up across setbacks
    walls = {}
    for i, (c, n, t) in enumerate(F):
        if abs(n[2]) > 0.12: continue
        nn = n[:2] / (np.linalg.norm(n[:2]) or 1); u = np.array([-nn[1], nn[0]]); s = c[:, :2] @ u
        walls.setdefault((round(math.atan2(nn[1], nn[0]) * 57.3 / 2), round(float((c[:, :2] @ nn).mean()) / 0.4)), []).append((s.min(), s.max(), i, u))
    info = {}
    for lst in walls.values():
        lst.sort(key=lambda x: x[0]); grp = [lst[0]]; hi = lst[0][1]
        def flush():
            lo, h_ = min(x[0] for x in grp), max(x[1] for x in grp)
            for x in grp: info[x[2]] = (x[3], lo, h_ - lo)
        for x in lst[1:]:
            if x[0] <= hi + 0.3: grp.append(x); hi = max(hi, x[1])
            else: flush(); grp = [x]; hi = x[1]
        flush()
    # curved / faceted facades: chain narrow facets that share a vertical edge so windows run around the curve
    nar = [i for i in info if info[i][2] < 3.2]
    if len(nar) > 2:
        E0, E1 = {}, {}
        for i in nar:
            c = F[i][0]; u = info[i][0]; s = c[:, :2] @ u; a, b = c[s.argmin(), :2], c[s.argmax(), :2]; z = (round(float(c[:, 2].max()) / 2), round(float(c[:, 2].min()) / 6))
            E0.setdefault((round(a[0] / .3), round(a[1] / .3), z), i); E1[i] = (round(b[0] / .3), round(b[1] / .3), z)
        nxt = {}
        for i in nar:
            j = E0.get(E1[i])
            if j is not None and j != i and float(info[i][0] @ info[j][0]) > .84: nxt[i] = j
        tails = set(nxt.values()); seen = set()
        for i in [e for e in nxt if e not in tails] + list(nxt):
            if i in seen: continue
            ch = [i]; seen.add(i)
            while ch[-1] in nxt and nxt[ch[-1]] not in seen: ch.append(nxt[ch[-1]]); seen.add(ch[-1])
            tot = sum(info[e][2] for e in ch); off = 0.0
            if len(ch) < 3 or tot < 2.5: continue
            for e in ch: u, s0, w = info[e]; info[e] = (u, s0 - off, tot); off += w
    # party walls: neighbour footprint directly outside the wall
    W = list(info); blind = {}
    if W:
        P = []; 
        for i in W:
            c, n, _ = F[i]; nn = n[:2] / (np.linalg.norm(n[:2]) or 1); u, lo, _w = info[i]; s = c[:, :2] @ u; m = c[:, :2].mean(0); m = m - u * (m @ u)
            for q in (.12, .5, .88): P.append(m + u * (s.min() + (s.max() - s.min()) * q) + nn * 0.9)
        a, b = _S["tree"].query(shapely.points(np.array(P)), predicate="intersects"); H = np.full(len(P), -1e9)
        for x, y in zip(a, b):
            if y != k: H[x] = max(H[x], roof_near(y, shapely.Point(P[x])))
        H = H.reshape(-1, 3)
        for j, i in enumerate(W): blind[i] = (H[j].min(), H[j].max())
    st = STYLES[o["style"]]; par = {"curtain": .6, "glassres": .9, "postwar": .8, "brownstone": .5}.get(st, 1.0)
    zlow = min(f[0][:, 2].min() for f in F); flat = [i for i, f in enumerate(F) if f[1][2] > .995]; sunk = set()
    props = rooftop(o, F, flat, par, st, k)
    if o.get("code") != "2110":
        for i in flat:
            if F[i][0][:, 2].min() - zlow > 3.5 and np.ptp(F[i][0][:, 0]) > 2 and np.ptp(F[i][0][:, 1]) > 2: sunk.add(i)
    V, N_, D, I = [], [], [], []; nv = 0
    for i, (c, n, t) in enumerate(F):
        zt = c[:, 2].max()
        if i in info:
            lo, hi = blind[i]
            if lo > zt + 0.2 and lo < 1e8: continue                       # completely hidden between buildings
            zb = c[:, 2].min()
            if zb > zlow + 2.5: c = c.copy(); c[c[:, 2] < zb + .05, 2] -= par + .1
            u, s0, w = info[i]; d = np.column_stack([c[:, :2] @ u - s0, np.full(len(c), w), np.full(len(c), zt), np.full(len(c), max(hi, -50))])
            t = np.asarray(t); m = np.cross(c[t[:, 1]] - c[t[:, 0]], c[t[:, 2]] - c[t[:, 0]]).sum(0)  # by the whole face: a first triangle that is a sliver may point the wrong way
            if m @ n < 0: t = t[:, ::-1]
        else:
            if i in sunk: c = c.copy(); c[:, 2] -= par
            d = np.column_stack([np.zeros(len(c)), np.full(len(c), -1.0), np.full(len(c), zt), np.full(len(c), -50.0)])
            t = np.asarray(t); m = np.cross(c[t[:, 1]] - c[t[:, 0]], c[t[:, 2]] - c[t[:, 0]]).sum(0)
            if m[2] < 0: t = t[:, ::-1]
        V.append(c); N_.append(np.tile(n, (len(c), 1))); D.append(d); I.append(t + nv); nv += len(c)
    if not V: return k, None
    V = np.concatenate(V)
    return k, (V.astype("f4"), np.concatenate(N_).astype("f4"), np.concatenate(D).astype("f4"), np.concatenate(I).astype("u4"), src, float(base), float(max(f[0][:, 2].max() for f in F)), props)

def chunk(ks): return [compile_one(k) for k in ks]

if __name__ == "__main__":
    t0 = time.time(); WORK.mkdir(parents=True, exist_ok=True); B = load_tables(); byid = {o["id"]: o for o in B}; print("tables", len(B), round(time.time() - t0, 1), flush=True)
    tr = Transformer.from_crs("EPSG:2263", CRS, always_xy=True); rej = 0; conflicts = []
    for gdb in glob.glob(str(RAW / "mp/**/DA1[23]_*.gdb"), recursive=True):
        _, _, geom, f = pyogrio.raw.read(gdb, layer="Buildings_3D_Multipatch")
        ok = [i for i, (b, d) in enumerate(zip(f[0], f[1])) if str(b).startswith("1") and int(d) in byid]
        G = shapely.from_wkb(geom[ok])
        G = shapely.transform(G, lambda c: np.column_stack([*(np.array(tr.transform(c[:, 0], c[:, 1])) - np.array([[OX], [OY]])), c[:, 2] * FT]), include_z=True)
        zb = shapely.bounds(G); zmax = np.array([shapely.get_coordinates(x, include_z=True)[:, 2].max() for x in G])
        for x, i, zm in zip(G, ok, zmax):
            o = byid[int(f[1][i])]; top = o["base"] + o["h"]
            # rebuilt since 2014: the model no longer describes this building
            if o["year"] >= 2015 or (zm < top - max(6, .12 * o["h"])): rej += 1; continue
            if zm > top + max(25, .45 * o["h"]) and o["bin"] not in (1015862, 1088469): conflicts.append((o["bin"], o["addr"], round(o["h"], 1), round(zm - o["base"], 1), o["year"]))
            o["wkb"] = shapely.to_wkb(x, output_dimension=3)
    print("model rejected as outdated", rej, round(time.time() - t0, 1), flush=True)
    (WORK / "height_conflicts.json").write_text(json.dumps(conflicts)); print("model taller than current record (model kept)", len(conflicts), conflicts[:12])
    PG, PH = osm_parts(); SH = yards.shed()  # The Shed shares a record with 15 Hudson Yards; src/shed.js draws it
    k = [i for i in range(len(PG)) if PG[i].intersection(SH).area < .7 * PG[i].area]; PG = [PG[i] for i in k]; PH = [PH[i] for i in k]; T = shapely.STRtree(PG); used = 0
    for o in B:
        if o["bin"] == yards.TOWER15: o["g"] = o["g"].difference(SH.buffer(.3)).buffer(-.5).buffer(.5); o["g"] = max(shapely.get_parts(o["g"]), key=lambda q: q.area); print("15 Hudson Yards without The Shed", round(o["g"].area))
    # the city file often splits one new tower's lot into several full-height records: merge them before matching
    grp = {}
    for o in B:
        if "wkb" not in o and o["h"] >= 60: grp.setdefault((o["bbl"], round(o["h"])), []).append(o)
    gone = set()
    for v in grp.values():
        v.sort(key=lambda o: -o["g"].area)
        for x in v[1:]:
            if x["g"].distance(v[0]["g"]) < 3: v[0]["g"] = shapely.unary_union([v[0]["g"], x["g"]]); v[0].setdefault("also", []).append(x["bin"]); gone.add(x["bin"])
    B[:] = [o for o in B if o["bin"] not in gone]; slab = []
    # towers that both city sources caught half-built: where the mapped volumes stand far above whatever would be drawn, take those with their mapped heights
    grown = []; BT = shapely.STRtree([o["g"] for o in B])
    for o in B:
        if o["g"].area < 200 or o["h"] < 8: continue
        idx = [i for i in T.query(o["g"], predicate="intersects") if PG[i].intersection(o["g"]).area > .7 * PG[i].area]
        if not idx: continue
        top = max(PH[i][1] for i in idx); now = o["h"] if "wkb" not in o else shapely.get_coordinates(shapely.from_wkb(o["wkb"]), include_z=True)[:, 2].max() - o["base"]; tall = shapely.unary_union([PG[i] for i in idx if PH[i][1] > .8 * top]).area
        if top < now * 1.35 + 12 or tall < max(150, .12 * o["g"].area): continue
        # a neighbour's tower may overhang this one (Central Park Tower over the Art Students League): that part is not ours
        up = [i for i in idx if PH[i][1] > .8 * top]
        if all(PH[i][0] > 0 for i in up) and any(B[j] is not o and B[j]["h"] > .8 * top and B[j]["g"].distance(PG[i]) < 1 for i in up for j in BT.query(PG[i].buffer(1))): continue
        o.pop("wkb", None); was = o["h"]; o["h"] = top; f = o["floors"]; o["floors"] = f = f if 2.7 < top / max(f, 1) < (7.5 if str(o["bin"]) in OVR else 6.5) else float(round(top / (3.2 if o["use"] == 1 else 4.0))); low = shapely.unary_union([PG[i] for i in idx if PH[i][0] < 1]); podium = min([PH[i][1] for i in idx if PH[i][1] > 8 and PH[i][0] < 1 and not PH[i][2]] + [25.0])
        o["parts"] = [(PG[i], *PH[i], podium * .6) for i in idx]; rest = o["g"].difference(low.buffer(.6)).buffer(-.5).buffer(.5); grown.append((o["bin"], o["addr"], o["year"], round(was), round(now), round(top), f))
        if rest.area > 25: o["parts"].append((rest, 0, min(podium, was), None, 0, None, 0))
    print("city sources too old, mapped volumes used:", len(grown)); print(*grown, sep="\n"); (WORK / "grown.json").write_text(json.dumps(grown))
    for o in B:
        if "wkb" in o or o["h"] < 20 or "parts" in o: continue
        near = o["g"].buffer(3)
        idx = [i for i in T.query(near, predicate="intersects") if PG[i].intersection(near).area > .7 * PG[i].area and PH[i][1] <= o["h"] * 1.12]
        top = max((PH[i][1] for i in idx), default=0); un = shapely.unary_union([PG[i] for i in idx]) if idx else None
        tall = shapely.unary_union([PG[i] for i in idx if PH[i][1] > .75 * top]).area if idx else 0
        if not idx or abs(top / o["h"] - 1) > .1 or (len(idx) < 2 and un.area > .85 * o["g"].area) or tall < 60:
            if o["h"] > 75 and o["g"].area > 1500: slab.append((o["bin"], o["addr"], round(o["h"]), round(o["g"].area)))
            continue
        k = o["h"] / top; low = shapely.unary_union([PG[i] for i in idx if PH[i][0] < 1]); podium = min([PH[i][1] for i in idx if PH[i][1] > 8 and PH[i][0] < 1 and not PH[i][2]] + [25.0])
        pr = [(PG[i], PH[i][0] * k, PH[i][1] * k, PH[i][2], PH[i][3] * k, PH[i][4], podium * .6) for i in idx]
        rest = o["g"].difference(low.buffer(.6)).buffer(-.5).buffer(.5)
        if rest.area > 25: pr.append((rest, 0, podium, None, 0, None, 0))
        o["parts"] = pr; used += 1
    print("merged split records", len(gone), "| tall new buildings still plain extrusions of a large footprint", len(slab), slab[:14])
    print("post-2014 towers with OSM setbacks", used, flush=True)
    st = dict(meta=[{k: o[k] for k in ("base", "h", "wkb", "bin", "floors", "year", "style", "code", "ang", "parts") if k in o} for o in B], geoms=np.array([o["g"] for o in B], object))
    for o, m in zip(B, st["meta"]):
        q = np.asarray(shapely.minimum_rotated_rectangle(o["g"]).exterior.coords) if o["g"].area > 1 else None
        m["ang"] = math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]) if q is not None else 0.0; o["ang"] = m["ang"]
    order = np.argsort([o["g"].centroid.y for o in B]); parts = np.array_split(order, 160); R = [None] * len(B)
    with cf.ProcessPoolExecutor(10, initializer=init, initargs=(st,)) as ex:
        for r in ex.map(chunk, parts):
            for k, x in r: R[k] = x
    print("compiled", round(time.time() - t0, 1), flush=True)
    lost = [B[k]["bin"] for k in range(len(B)) if not R[k]]
    if len(lost) > 20: raise SystemExit(f"{len(lost)} buildings produced no geometry, e.g. {lost[:10]}: refusing to write an incomplete city")
    if lost: print("no geometry for", lost)
    keep = [k for k in range(len(B)) if R[k]]; vo = np.cumsum([0] + [len(R[k][0]) for k in keep]); io = np.cumsum([0] + [R[k][3].size for k in keep])
    np.savez(WORK / "buildings.npz", V=np.concatenate([R[k][0] for k in keep]), N=np.concatenate([R[k][1] for k in keep]), D=np.concatenate([R[k][2] for k in keep]), I=np.concatenate([R[k][3].ravel() for k in keep]), vo=vo, io=io)
    P = [(i, *q) for i, k in enumerate(keep) for q in R[k][7]]; np.save(WORK / "props.npy", np.array(P, "f8")); print("rooftop props", len(P))
    A = []
    for k in keep:
        o = B[k]; c = o["g"].representative_point(); r = R[k]
        A.append(dict(bin=o["bin"], id=o["id"], bbl=o["bbl"], a=o["addr"], y=o["year"], h=round(o["h"], 2), base=round(r[5], 2), g=round(o["base"], 2), top=round(r[6], 2), fl=o["floors"], st=o["style"], u=o["use"], cls=o["cls"], r=o["retail"], e=o["est"], src=r[4], also=o.get("also", []), x=round(c.x, 2), n=round(c.y, 2), code=o["code"], ang=round(o["ang"], 3), area=round(o["g"].area, 1)))
    (WORK / "buildings.json").write_text(json.dumps(A, separators=(",", ":")))
    print("buildings", len(keep), "from model", sum(a["src"]==1 for a in A), "verts", vo[-1], "tris", io[-1] // 3, "time", round(time.time() - t0, 1))
    import collections; print(collections.Counter(STYLES[a["st"]] for a in A), "est flags", collections.Counter(a["e"] for a in A))
