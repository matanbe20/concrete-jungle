"""The Hudson shore from the Battery to Inwood: decks of piers at their real level (the terrain survey drops to the water under many of them), piers and docks the city's survey lacks,
esplanade paving, the Greenway's bike path, railings, lamps, trees, piles, stone embankment, and the ground of Little Island.
Outlines: NYC Open Data hydro structures and OpenStreetMap (ODbL, pipeline/hudson_osm.py). By rule, not surveyed: spacing of piles, railing type per stretch, single stones. Little Island: published summit 19 m, other heights follow the mapped stairs' step counts.
build_tiles.setup() calls prepare(); everything else reads data/work/hudson.pkl."""
import json, math, pickle, numpy as np, shapely
from shapely import STRtree
from config import *
LL = [(40.7005, -74.0165), (40.7055, -74.0185), (40.7180, -74.0163), (40.7290, -74.0118), (40.7430, -74.0095), (40.7570, -74.0045), (40.7720, -73.9945), (40.7990, -73.9750), (40.8250, -73.9590), (40.8500, -73.9465), (40.8720, -73.9310), (40.8790, -73.9260)]
_x, _y = to_m.transform([b for _, b in LL], [a for a, _ in LL]); SX, SY = np.array(_x) - OX, np.array(_y) - OY
ZONE = shapely.Polygon(np.r_[np.column_stack([SX - 480, SY]), np.column_stack([SX + 170, SY])[::-1]])
ISLAND, BRIDGES, INTREPID = 833335529, (1169234796, 1169234797), 50603780
SHIPS = dict(intrepid=INTREPID, growler=53142768, lilac=641349900, zwicker=641349898, harvey=263202827, fryingpan=263202828)
BATTERY, BPC, STONE = -4905, -3425, 4480  # south of BATTERY the Battery's own railing; to BPC Battery Park City; north of STONE an embankment of loose stone
WORKING = np.array([(-2290, -2109), (-2102, -306), (-2092, -195), (-2077, -84), (-1547, 1249), (-1505, 1339), (-1494, 1518), (-1427, 1640), (-1265, 1851), (-1193, 1995), (-1116, 2135), (-1073, 2294), (-991, 2334), (-951, 2360), (-809, 2710), (-796, 2784), (-2714, -3713), (2214, 8241), (-1976, 453)], float)  # not parks: a timber kerb, no railing
OLD = [((-2010, -640), (-2165, -580), 22), ((-2030, -800), (-2190, -830), 16), ((-2118, -1372), (-2230, -1392), 18), ((-2222, -2640), (-2330, -2655), 14), ((-2262, -2905), (-2370, -2918), 14), ((-1890, 560), (-2010, 625), 16), ((-215, 3700), (-330, 3765), 16), ((-140, 3860), (-250, 3925), 16)]  # fields of old piles where piers stood; the fields are real, single piles are not surveyed
osm = lambda: json.loads((RAW / "hudson_osm.json").read_text())
_S = None
def state():
    global _S
    if _S is None: _S = pickle.load(open(WORK / "hudson.pkl", "rb")); _S["tree"] = STRtree([d["p"].buffer(.06) for d in _S["decks"]]); from scipy.spatial import cKDTree; _S["quaytree"] = cKDTree(_S["quay"][:, :2]); _S["wet"] = _S["river"].buffer(-.7); shapely.prepare(_S["wet"]); shapely.prepare(_S["river"]); _S["fixed"] = shapely.union_all([d["p"] for d in _S["decks"] if d["k"] != "float"]); shapely.prepare(_S["fixed"]); shapely.prepare(_S["region"])
    return _S
polys = lambda g: [q for p in shapely.get_parts(g) for q in (polys(p) if p.geom_type == "GeometryCollection" else [p]) if q.geom_type == "Polygon" and not q.is_empty]
# ---- Little Island: thin-plate surface through known levels (x, y, metres above sea)
PTS = np.array([(-2078, -676, 5.0), (-2072, -753, 5.2), (-2080, -700, 5.0), (-2094, -684, 5.1), (-2091, -715, 5.4), (-2095, -735, 5.3), (-2109, -678, 9.4), (-2117, -682, 9.0), (-2126, -652, 10.2), (-2139, -682, 5.2), (-2131, -668, 6.6), (-2128, -692, 7.0), (-2146, -690, 6.6), (-2103, -739, 5.3), (-2118, -742, 11.6), (-2134, -735, 12.8), (-2138, -706, 9.4), (-2156, -706, 11.0), (-2145, -737, 17.2), (-2168, -733, 19.0), (-2152, -745, 15.0), (-2112, -761, 5.0), (-2110, -752, 5.6), (-2130, -757, 9.5), (-2088, -768, 8.6), (-2080, -776, 8.0), (-2100, -772, 6.2), (-2048, -707, 6.4), (-2062, -722, 8.6), (-2057, -745, 6.4), (-2045, -690, 5.2), (-2056, -684, 5.0)], float)
_tp = None
def hill(x, y):
    global _tp
    if _tp is None: from scipy.interpolate import RBFInterpolator; _tp = RBFInterpolator(PTS[:, :2], PTS[:, 2], kernel="thin_plate_spline", smoothing=2)
    return np.clip(_tp(np.column_stack([x, y])), 4.6, 19)
def level(x, y, z):
    """Terrain with the decks in place."""
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8")
    if x.ndim != 1 or not len(x) or x.min() > 5400 or not (WORK / "hudson.pkl").exists(): return z
    k = np.flatnonzero((x > np.interp(y, SY, SX) - 490) & (x < np.interp(y, SY, SX) + 180))
    if not len(k): return z
    S = state(); z = np.array(np.broadcast_to(z, x.shape), "f8"); q = S["quay"]; dd, j = S["quaytree"].query(np.column_stack([x[k], y[k]]), distance_upper_bound=15); f = np.isfinite(dd) & ~shapely.contains_xy(S["wet"], x[k], y[k]); i, e = k[f], q[j[f], 2]; z[i] = np.maximum(z[i], np.minimum(e, z[i] + 6)); p, d = S["tree"].query(shapely.points(x[k], y[k]), predicate="intersects")
    if not len(p): return z
    o = np.argsort([S["decks"][i]["lv"] for i in d], kind="stable")  # the highest deck wins
    for n in np.unique(d[o]):
        i = k[p[d == n]]; D = S["decks"][n]
        if D["k"] == "island": z[i] = hill(x[i], y[i])
        elif D["k"] == "bridge": a, b = np.array(D["ax"][:2]), np.array(D["ax"][2:]); t = np.clip(((np.column_stack([x[i], y[i]]) - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); z[i] = 2.6 + (5.0 - 2.6) * t
        else: z[i] = np.where(z[i] > D["lv"] + 1.2, z[i], D["lv"])
    return z
def grid(x, y, z):
    """The coarse height grid people stand on: points just off a deck or quay take its level, so nobody sinks at the edge."""
    S = state(); k = np.flatnonzero(shapely.contains_xy(ZONE, x, y) & (z < 2.6))
    if not len(k): return z
    q = shapely.points(x[k], y[k]); T = STRtree([d["p"] for d in S["decks"] if d["k"] != "float"]); G = T.geometries; i, j = T.query_nearest(q, max_distance=12); z = np.array(z, "f8")
    if len(i): c = shapely.get_coordinates(shapely.line_interpolate_point(shapely.boundary(G[j]), shapely.line_locate_point(shapely.boundary(G[j]), q[i]))); z[k[i]] = np.maximum(z[k[i]], level(c[:, 0], c[:, 1], np.zeros(len(c))))
    d, j = S["quaytree"].query(np.column_stack([x[k], y[k]]), distance_upper_bound=14); f = np.isfinite(d); z[k[f]] = np.maximum(z[k[f]], S["quay"][j[f], 2])
    return z
def prepare(raw_z, survey, water):
    """survey: the city's pier outlines, water: its river outlines (local metres)."""
    rng = np.random.default_rng(4); D = osm(); decks = []; sv = [g for g in survey if ZONE.contains(g.representative_point())]; fl, fx = [], []
    for o in D:
        t = o["tags"]
        if t.get("man_made") != "pier" or t.get("bridge:support"): continue
        p = np.array(o["p"]); g = shapely.make_valid(shapely.Polygon(p)) if o["closed"] and len(p) > 3 else shapely.LineString(p).buffer(1.5 if shapely.LineString(p).length > 45 else .75, cap_style="flat", join_style="mitre")
        if not ZONE.contains(g.representative_point()) or g.area < 5 or o["id"] == ISLAND: continue
        (fl if t.get("floating") == "yes" or "Boat Basin" in t.get("name", "") or (not o["closed"] and t.get("floating") != "no") else fx).append(g)
    F = shapely.union_all(fl)
    def dem(g): x0, y0, x1, y1 = g.bounds; q = rng.uniform((x0, y0), (x1, y1), (500, 2)); q = q[shapely.contains_xy(g, q)]; return raw_z(q[:, 0], q[:, 1]) if len(q) else np.zeros(1)
    solid = [g for g in sv if not (g.area < 1400 and np.median(dem(g)) < .9 and shapely.intersection(shapely.make_valid(g), F.buffer(3)).area > .3 * g.area)] + fx; W = shapely.union_all([shapely.intersection(shapely.make_valid(w), ZONE) for w in water if w.intersects(ZONE)]); shapely.prepare(W)
    U = shapely.union_all([shapely.make_valid(g) for g in solid]).buffer(.4, join_style="mitre").buffer(-.4, join_style="mitre")
    for g in polys(U):
        z = dem(g); hi = z[z > 1.3]; lv = float(np.clip(np.median(hi), 1.9, 3.4)) if len(hi) > .15 * len(z) else 2.35; decks.append(dict(p=g, k="pier", lv=round(lv, 2)))
    by = {o["id"]: o for o in D}; isl = shapely.Polygon(by[ISLAND]["p"]); W = shapely.union(W, isl.buffer(4)); shapely.prepare(W); decks.append(dict(p=isl, k="island", lv=5.))
    for i, ax in zip(BRIDGES, ((-2022, -781, -2072, -753), (-2001, -690, -2078, -676))): decks.append(dict(p=shapely.difference(shapely.make_valid(shapely.Polygon(by[i]["p"])), isl), k="bridge", lv=4., ax=ax))
    decks += [dict(p=g, k="float", lv=.55) for g in polys(shapely.difference(F, shapely.union(U, isl)))]
    fixed = shapely.union_all([d["p"] for d in decks if d["k"] != "float"]); river = shapely.difference(W, fixed); edge = shapely.difference(shapely.boundary(river), shapely.boundary(ZONE).buffer(1)); edge = shapely.line_merge(shapely.union_all([l for l in shapely.get_parts(edge) if l.geom_type == "LineString"]))
    shore = [l for l in shapely.get_parts(edge) if l.length > 3]; near = shapely.union_all(shore)
    region = shapely.intersection(shapely.union(near.buffer(62), fixed), shapely.box(-3300, BATTERY, 6000, 3350)); region = shapely.difference(region, shapely.box(-2520, -4905, 0, -4700))
    cyc = shapely.union_all([shapely.LineString(o["p"]).buffer(2.0, cap_style="flat") for o in D if o["tags"].get("highway") == "cycleway" and shapely.LineString(o["p"]).distance(near) < 110 and not o["tags"].get("bridge")])
    from scipy.ndimage import median_filter
    QY = []; land = lambda p: ~shapely.contains_xy(W, p[:, 0], p[:, 1])
    for l in shore:
        t = np.arange(0, l.length, 4.); c = shapely.get_coordinates(shapely.line_interpolate_point(l, t)); e = shapely.get_coordinates(shapely.line_interpolate_point(l, np.minimum(t + 1, l.length))) - shapely.get_coordinates(shapely.line_interpolate_point(l, np.maximum(t - 1, 0))); n = np.column_stack([-e[:, 1], e[:, 0]]) / np.maximum(np.hypot(*e.T), 1e-6)[:, None]; n *= np.where(shapely.contains_xy(river, c[:, 0] + n[:, 0], c[:, 1] + n[:, 1]), -1, 1)[:, None]; v = np.stack([np.where(land(c + n * a), raw_z(*(c + n * a).T), np.nan) for a in (8, 11, 14)]); ok = np.isfinite(v).all(0) & (c[:, 1] < STONE)
        if ok.sum() < 2: continue
        h = median_filter(np.median(v[:, ok], 0), min(15, ok.sum()), mode="nearest"); g = (h > 1.1) & (h < 4.6); QY.append(np.column_stack([c[ok][g], h[g] - .03]))
    pickle.dump(dict(moat=shapely.difference(isl.buffer(4), fixed), quay=np.concatenate(QY), decks=decks, shore=shore, region=region, river=river, cycle=cyc, cyclelines=[np.array(o["p"]) for o in D if o["tags"].get("highway") == "cycleway" and shapely.LineString(o["p"]).distance(near) < 110 and not o["tags"].get("bridge")]), open(WORK / "hudson.pkl", "wb")); global _S; _S = None
    print("Hudson: decks", {k: sum(d["k"] == k for d in decks) for k in ("pier", "island", "bridge", "float")}, "shore km", round(sum(l.length for l in shore) / 1000, 1), "bike path m2", round(cyc.area), flush=True)
    return [d["p"] for d in decks] + [g for g in survey if not ZONE.contains(g.representative_point())]
# ---- ground of one tile
area = lambda g: shapely.union_all(polys(g)) if polys(g) else shapely.Polygon()
safe = lambda op, a, b: area(op(shapely.set_precision(area(a), .001), shapely.set_precision(area(b), .001), grid_size=.001))
def lines(g): return [l for l in shapely.get_parts(g) if l.geom_type == "LineString" and l.length > .05]
def edges(m, l, up):
    """Skirts along a piece of the land's outline (land on its left). Returns False where the general rule should draw it."""
    b = l.bounds
    if not ZONE.intersects(shapely.box(*b)): return False
    S = state(); q = np.asarray(shapely.segmentize(l, 6).coords)[:, :2]; mid = (q[1:] + q[:-1]) / 2; d = q[1:] - q[:-1]; n = np.column_stack([d[:, 1], -d[:, 0]]) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; kind = np.full(len(mid), -1); i, j = S["tree"].query(shapely.points(mid - n * .3), predicate="intersects")
    for a, c in zip(i, j): kind[a] = max(kind[a], c)
    out = shapely.contains_xy(shapely.union(S["river"], S["fixed"]), mid[:, 0] + n[:, 0] * .5, mid[:, 1] + n[:, 1] * .5); a = 0
    while a < len(mid):
        e = a + 1
        while e < len(mid) and kind[e] == kind[a]: e += 1
        s = shapely.LineString(q[a:e + 1]); k = S["decks"][kind[a]]["k"] if kind[a] >= 0 else None; c = lambda v: (lambda x, y: np.full(len(x), v))
        if k in ("pier", "bridge"): m.strip(s, "deckedge", lambda x, y: up(x, y) - (1.05 if k == "pier" else .7), up)
        elif k == "float": m.strip(s, "timber", c(-.25), up)
        elif k == "island": m.strip(s, "deckedge", lambda x, y: up(x, y) - .4, up)
        elif mid[a, 1] > STONE and out[a:e].any(): stones(m, q[a:e + 1], up)
        else: m.strip(s, "bulkhead", c(-3.), up)
        a = e
    return True
def stones(m, q, up):
    """Embankment of loose stone: an uneven slope from the edge of the land to below the water."""
    p = np.asarray(shapely.segmentize(shapely.LineString(q), 1.15).coords)[:, :2]; d = np.gradient(p, axis=0); n = np.column_stack([d[:, 1], -d[:, 0]]) / np.maximum(np.hypot(*d.T), 1e-6)[:, None]; h = np.maximum(up(p[:, 0], p[:, 1]), .4); R = []
    for r, (o, f) in enumerate(((0, 1), (.9, .86), (1.9, .62), (3.0, .36), (4.1, .10), (5.2, -.35))):
        v = p + n * o; w = np.sin(v[:, 0] * 12.9898 + v[:, 1] * 78.233 + r) * 43758.5453; w = w - np.floor(w); u = np.sin(v[:, 1] * 39.346 + v[:, 0] * 11.135 + r) * 24634.6345; u = u - np.floor(u); j = min(r, 1); R.append(np.column_stack([v + n * (w - .5)[:, None] * .8 * j, h * f + (u - .5) * .75 * j]))
    k = len(p); V = np.concatenate(R); I = []
    for r in range(5): i = np.arange(k - 1) + r * k; I += [np.column_stack([i, i + k, i + 1]), np.column_stack([i + 1, i + k, i + k + 1])]
    m.add(V, "riprap", np.concatenate(I))
def ground(m, box, left, drape, cells, tree, up, ribbon, clip):
    """Bike path and paving; returns what is left for the other rules. Called after lawns and courts are cut out."""
    if not ZONE.intersects(box): return left
    S = state(); reg = area(shapely.intersection(S["region"], box))
    if reg.is_empty: return left
    g = safe(shapely.intersection, reg, left)
    wood = shapely.union_all([d["p"] for d in S["decks"] if d["k"] == "float"] or [shapely.Polygon()]); w = safe(shapely.intersection, g, wood); drape(m, w, "timber", up, cells, tree); g = safe(shapely.difference, g, wood); drape(m, g, "esplanade", up, cells, tree); return safe(shapely.difference, left, reg)
def cycle(m, box, left, drape, cells, tree, up, ribbon):
    if not ZONE.buffer(150).intersects(box): return left
    S = state(); c = shapely.intersection(S["cycle"], box); g = safe(shapely.intersection, c, left)
    if g.is_empty: return left
    drape(m, g, "cycle", up, cells, tree); b = box.bounds
    for p in S["cyclelines"]:
        l = shapely.LineString(p)
        for s in np.arange(1.5, l.length - 3, 7.5):
            a, e = l.interpolate(s), l.interpolate(s + 2.4); d = np.array([e.x - a.x, e.y - a.y]); w = np.hypot(*d)
            if w > 2.2 and b[0] <= a.x < b[2] and b[1] <= a.y < b[3] and g.contains(a) and g.contains(e): d /= w; ribbon(m, np.array([a.x, a.y]), d, np.array([-d[1], d[0]]), 2.4, .11, "yellow", up)
    return safe(shapely.difference, left, c)
def undersides(m, box):
    S = state()
    for i in S["tree"].query(box, predicate="intersects"):
        D = S["decks"][i]
        if D["k"] != "pier": continue  # the island's own pots close the view
        z = D["lv"] - .95
        for q in polys(shapely.intersection(D["p"], box)): m.poly(q, "under", lambda x, y: np.full(len(x), z))
        inner = D["p"].buffer(-5.5)
        for p in polys(inner):
            for r in (p.exterior, *p.interiors):
                for l in lines(shapely.intersection(shapely.LineString(r.coords), box)): m.strip(l, "under", lambda x, y: np.full(len(x), -1.5), lambda x, y: np.full(len(x), z + .02))
def craft(t):
    """The canopy height map takes aircraft and ships on show for trees."""
    if not ZONE.intersects(shapely.box(*t[:, :2].min(0), *t[:, :2].max(0)) if len(t) else shapely.Point(1e6, 1e6)): return np.zeros(len(t), bool)
    A = shapely.union_all([shapely.make_valid(shapely.Polygon(o["p"])).buffer(14 if o["tags"].get("historic") == "aircraft" else 4) for o in osm() if o.get("closed") and len(o["p"]) > 3 and (o["tags"].get("historic") in ("aircraft", "ship") or o["id"] in SHIPS.values())]); shapely.prepare(A); return shapely.contains_xy(A, t[:, 0], t[:, 1])
def trees(have, b):
    """Mapped trees near the water that the city's lists lack, as rows x, y, trunk, kind, height."""
    from scipy.spatial import cKDTree
    S = state(); T, H = [], []
    for o in osm():
        if o["tags"].get("natural") == "tree":
            x, y = o["p"][0]
            if b[0] <= x < b[2] and b[1] <= y < b[3]: T.append((x, y)); H.append(o["tags"].get("leaf_type") == "needleleaved" or o["tags"].get("leaf_cycle") == "evergreen")
    if not T: return np.zeros((0, 5))
    T, H = np.array(T), np.array(H); k = np.ones(len(T), bool) if not len(have) else cKDTree(have[:, :2]).query(T)[0] > 3.2; T, H = T[k], H[k]; r = np.modf(np.abs(np.sin(T[:, 0] * 12.9898 + T[:, 1] * 78.233)) * 43758.5453)[0]; isl = shapely.contains_xy(S["decks"][[d["k"] for d in S["decks"]].index("island")]["p"], T[:, 0], T[:, 1]); H |= isl & (r < .42)
    return np.column_stack([T, np.full(len(T), 8.), np.where(H, 4, (r * 97 % 4).astype(int)), np.where(isl, 4.6 + 3.4 * r, 6.5 + 4.5 * r)])
# ---- things that stand on it, for build_details.py
def railed(p):
    S = state(); T = STRtree(S["shore"]); k = np.zeros(len(p), bool); k[np.unique(T.query(shapely.points(p), predicate="dwithin", distance=3.)[0])] = True; return k & (p[:, 1] > BATTERY) & (p[:, 1] < STONE)
def dry(p): return shapely.contains_xy(state()["fixed"], p[:, 0], p[:, 1])
def inregion(p): return shapely.contains_xy(state()["region"], p[:, 0], p[:, 1])
def furnish(put, Z, road, foot):
    S = state(); W = S["river"]; shapely.prepare(W); up = lambda p: Z(p[:, 0], p[:, 1]) + .15; rng = np.random.default_rng(21); n_ = {}
    fence = STRtree([shapely.LineString(o["p"]) for o in osm() if o["tags"].get("barrier") == "fence"]); dk = [d for d in S["decks"]]; pier = [d for d in dk if d["k"] == "pier"]; PT = STRtree([d["p"].buffer(.6) for d in pier]); work = np.zeros(len(pier), bool); work[STRtree([d["p"] for d in pier]).query_nearest(shapely.points(WORKING), max_distance=12)[1]] = True
    for l in S["shore"]:
        q = shapely.get_coordinates(shapely.segmentize(l, 2.4)); a, b = q[:-1], q[1:]; L = np.hypot(*(b - a).T); ok = L > .3; a, b, L = a[ok], b[ok], L[ok]
        if not len(a): continue
        m = (a + b) / 2; u = (b - a) / L[:, None]; n = np.column_stack([-u[:, 1], u[:, 0]]); s = np.where(shapely.contains_xy(W, m[:, 0] + n[:, 0] * .4, m[:, 1] + n[:, 1] * .4), 1, -1); n = n * s[:, None]; p = m - n * .4; z = np.minimum(up(a - n * .4), up(b - n * .4)); y = m[:, 1]; on = np.full(len(m), -1); i, j = PT.query(shapely.points(p), predicate="intersects"); on[i] = j; wk = (on >= 0) & work[np.maximum(on, 0)]; clear = np.ones(len(p), bool); clear[np.unique(foot.query(shapely.points(p), predicate="dwithin", distance=.6)[0])] = False; clear[np.unique(road.query(shapely.points(p), predicate="within")[0])] = False
        ry = np.arctan2(u[:, 1], u[:, 0]) + np.where(s > 0, np.pi, 0)
        for k, c in (("railb", (y > BATTERY) & (y < BPC) & ~wk), ("railh", (y >= BPC) & (y < STONE) & ~wk), ("string", wk)):
            c = c & clear & (z > 1.0); put(k, p[c, 0], p[c, 1], z[c], ry[c], L[c], 1, 1); n_[k] = n_.get(k, 0) + int(c.sum())
    P = []
    for d in pier + [d for d in dk if d["k"] == "bridge"]:
        for o, sp in ((.7, 3.6), (3.6, 4.4)):
            for g in polys(d["p"].buffer(-o)) if d["k"] == "pier" else polys(d["p"].buffer(-.5))[:1 if o < 1 else 0]:
                e = g.exterior; k = max(2, int(e.length / (sp if d["k"] == "pier" else 7))); c = shapely.get_coordinates(shapely.line_interpolate_point(e, np.arange(k) / k * e.length)); c = c[~shapely.contains_xy(shapely.difference(ZONE, shapely.union(W, S["fixed"])), c[:, 0], c[:, 1])]; P.append(np.column_stack([c, (up(c) if d["k"] == "bridge" else np.full(len(c), d["lv"])) - .9, np.full(len(c), .2)]))
    P = np.concatenate(P); put("pile", P[:, 0], P[:, 1], P[:, 2], rng.random(len(P)) * 6.28, 1, 1, 1); n_["piles"] = len(P); O = []
    for (x0, y0), (x1, y1), w in OLD:
        a, e = np.array([x0, y0], float), np.array([x1, y1], float); d = e - a; L = np.hypot(*d); d /= L; t = np.array([-d[1], d[0]]); s, o = np.meshgrid(np.arange(0, L, 3.4), np.linspace(-w / 2, w / 2, max(3, int(w / 3)))); q = a + s.ravel()[:, None] * d + o.ravel()[:, None] * t + rng.normal(0, .35, (s.size, 2)); r = rng.random(len(q)); edge = np.abs(o.ravel()) > w / 2 - 2; q = q[r < np.where(edge, .62, .26)]; q = q[shapely.contains_xy(W, q[:, 0], q[:, 1])]; O.append(q)
    q = np.array([o["p"][0] for o in osm() if o["tags"].get("seamark:type") == "pile"]); O = np.concatenate([*O, q]); put("pile", O[:, 0], O[:, 1], np.r_[rng.gamma(3, .24, len(O) - len(q)) + .1, np.full(len(q), 3.2)], rng.random(len(O)) * 6.28, 1, 1, 1); n_["old piles"] = len(O)
    p = np.array([o["p"][0] for o in osm() if o["tags"].get("highway") == "street_lamp"]); p = p[inregion(p)]; k = np.ones(len(p), bool); k[np.unique(road.query(shapely.points(p), predicate="dwithin", distance=1.2)[0])] = False; k[np.unique(foot.query(shapely.points(p), predicate="within")[0])] = False; p = p[k]
    from scipy.spatial import cKDTree
    Q = []  # few lamps of the esplanades are mapped: a row 4.6 m from the edge, wherever no mapped one is near
    for l in S["shore"]:
        t = np.arange(9, l.length - 4, 23.); 
        if not len(t): continue
        a = shapely.get_coordinates(shapely.line_interpolate_point(l, t)); e = shapely.get_coordinates(shapely.line_interpolate_point(l, t + 1)) - a; n = np.column_stack([-e[:, 1], e[:, 0]]) / np.maximum(np.hypot(*e.T), 1e-6)[:, None]; n *= np.where(shapely.contains_xy(S["river"], a[:, 0] + n[:, 0], a[:, 1] + n[:, 1]), -1, 1)[:, None]; Q.append(a + n * 4.6)
    q = np.concatenate(Q); z = up(q); wood = shapely.union_all([d["p"] for d, w in zip(pier, work) if w] + [d["p"].buffer(6) for d in dk if d["k"] in ("float", "island", "bridge")]); c = (q[:, 1] > BATTERY) & (q[:, 1] < 3300) & inregion(q) & ~shapely.contains_xy(S["river"], q[:, 0], q[:, 1]) & ~shapely.contains_xy(wood, q[:, 0], q[:, 1]) & (z > 1.6) & (z < 5) & (cKDTree(p).query(q)[0] > 15); c[np.unique(road.query(shapely.points(q), predicate="dwithin", distance=1.2)[0])] = False; c[np.unique(foot.query(shapely.points(q), predicate="dwithin", distance=1.)[0])] = False; c[np.unique(STRtree([S["cycle"]]).query(shapely.points(q), predicate="within")[0])] = False; q = q[c]
    keep = np.ones(len(q), bool)
    for i, j in sorted(cKDTree(q).query_pairs(13)):
        if keep[i]: keep[j] = False
    p = np.concatenate([p, q[keep]]); n_["lamps filled in"] = int(keep.sum()); b = p[:, 1] < BPC
    near = shapely.union_all(S["shore"]); c = shapely.get_coordinates(shapely.line_interpolate_point(near, shapely.line_locate_point(near, shapely.points(p)))); v = c - p; ry = np.arctan2(v[:, 0], -v[:, 1]); put("lampb", p[b, 0], p[b, 1], up(p[b]), ry[b]); put("lamph", p[~b, 0], p[~b, 1], up(p[~b]), ry[~b]); n_["lamps"] = len(p); print("Hudson shore", n_)
def strolls():  # drawn with a crowd of their own, thinner than on the plazas
    """Lines people walk along: the esplanade a few metres from the water, and the length of the public piers."""
    S = state(); R = []; W = S["river"]
    for l in S["shore"]:
        if l.length < 90: continue
        for s in np.arange(0, l.length - 60, 95):
            t = np.arange(s, min(s + 95, l.length) + .1, 5); c = shapely.get_coordinates(shapely.line_interpolate_point(l, t)); d = c[-1] - c[0]; h = np.hypot(*d)
            if h < .9 * (t[-1] - t[0]) or c[0, 1] < BATTERY + 40 or c[0, 1] > 4300: continue
            n = np.array([-d[1], d[0]]) / h; k = -1 if shapely.contains_xy(W, *(c[len(c) // 2] + n * 3)) else 1; q = c + n * k * 5.2; R.append((shapely.get_coordinates(shapely.simplify(shapely.LineString(q), .4)).round(1).tolist(), 4))
    isl = next(d["p"] for d in S["decks"] if d["k"] == "island").buffer(60)
    for o in osm():
        if o["tags"].get("highway") in ("footway", "pedestrian") and not o["closed"] and "layer" in o["tags"] and o["tags"]["layer"] != "-1":
            l = shapely.LineString(o["p"])
            if l.length > 30 and isl.contains(l): R.append((shapely.get_coordinates(shapely.simplify(l, .5)).round(1).tolist(), 2.2))
    return R
if __name__ == "__main__":  # src/hudson.json: what src/hudson.js models by hand
    D = {o["id"]: o for o in osm()}; isl = shapely.Polygon(D[ISLAND]["p"]); c = np.array(isl.centroid.coords[0]); r = shapely.get_coordinates(shapely.minimum_rotated_rectangle(isl)); u = (r[1] - r[0]) / np.hypot(*(r[1] - r[0])); v = np.array([-u[1], u[0]]); P = []
    for i in range(-7, 8):
        for j in range(-7, 8):
            p = c + u * (i * 8.6) + v * (j * 8.6 + (i % 2) * 4.3)
            if isl.buffer(-2.2).contains(shapely.Point(p)): P.append(p)
    P = np.array(P); z = hill(P[:, 0], P[:, 1]); e = shapely.distance(isl.boundary, shapely.points(P)); st = state(); ship = {k: D[i]["p"] for k, i in SHIPS.items()}
    J = dict(isle=[list(p) for p in isl.exterior.coords], frame=[*c.round(2).tolist(), *u.round(5).tolist()], pots=np.column_stack([P, z, e]).round(2).tolist(), ships=ship, planes=[dict(n=o["tags"].get("name", ""), p=o["p"]) for o in D.values() if o["tags"].get("historic") == "aircraft"], decks=[dict(x=round(d["p"].centroid.x, 1), n=round(d["p"].centroid.y, 1), a=round(d["p"].area), lv=d["lv"], k=d["k"]) for d in st["decks"] if d["p"].area > 400])
    (ROOT / "src/hudson.json").write_text(json.dumps(J, separators=(",", ":")))
    print("pots", len(P), "planes", len(J["planes"]), "decks", len(J["decks"]))
