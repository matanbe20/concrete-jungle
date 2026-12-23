"""The High Line: axis, edges, surveyed deck heights, street crossings, buildings above it, paths and stairs -> src/highline.json (built by src/highline.js). Run after build_tiles.py.
Outline: NYC Parks Properties; north of 30th Street, where that ends, a strip round the mapped path. Heights: the city's spot elevations on the deck (sub_code 300020). Paths, stairs: OpenStreetMap (highline_osm.py)."""
import gzip, json, numpy as np, shapely
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, shape
from config import *
T = Transformer.from_crs(4326, 32118, always_xy=True); O0 = np.array(T.transform(-73.985656, 40.748433)); STEP = 2.0; OVER = (1062, 8471, 19121, 44677, 19756)  # The Standard, 450 West 14th Street, Chelsea Market (two blocks), 515 West 18th Street
loc = lambda g: shapely.transform(shape(g), lambda a: np.column_stack(T.transform(a[:, 0], a[:, 1])) - O0)
geo = lambda d: d.get("geometry") or next((v for k, v in d.items() if "geom" in k), None)
def rows(f): return (json.loads(l) for l in gzip.open(RAW / f"{f}.ndjson.gz", "rt", encoding="utf8"))
def smooth(a, s):
    n = int(s * 3); k = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2); k /= k.sum(); pad = lambda v: np.r_[2 * v[0] - v[n:0:-1], v, 2 * v[-1] - v[-2:-n - 2:-1]]; return np.apply_along_axis(lambda v: np.convolve(pad(v), k, "valid"), 0, a)
def even(p, step=STEP): L = LineString(p); return np.array([L.interpolate(s).coords[0] for s in np.linspace(0, L.length, int(round(L.length / step)) + 1)])
def normals(p): d = np.gradient(p, axis=0); d /= np.hypot(*d.T)[:, None]; return np.column_stack([d[:, 1], -d[:, 0]])  # to the right of the way north
def main():
    ways = json.load(open(RAW / "highline_osm.json")); foot = [w for w in ways if w["t"].get("highway") == "footway" and w["t"].get("name") == "High Line"]
    park = next(max(shapely.get_parts(loc(geo(d))), key=lambda p: p.area) for d in rows("parks") if "The High Line" in str(d.get("properties", d).get("park_name")))
    spots = []
    for d in rows("spots"):
        p = d.get("properties") or d
        if p.get("sub_code") == "300020":
            q = np.array(loc(geo(d)).centroid.coords[0])
            if -2150 < q[0] < -1250 and -1050 < q[1] < 900: spots.append((*q, float(p["elevation"]) * .3048))
    spots = np.array(spots); yard = np.array(next(w["p"] for w in foot if w["id"] == 1168715452))[::-1]
    on = np.array([park.buffer(1).contains(Point(q[:2])) or LineString(yard).distance(Point(q[:2])) < 9 for q in spots]); main_ = on & ~((spots[:, 0] > -1376) & (spots[:, 1] > 380)); m = spots[main_]
    # guide: south to north through the surveyed points, then west and round the yard
    a = m[m[:, 1] < 400]; a = a[np.argsort(a[:, 1])];
    west = np.array([w for w in [(-1396, 480), (-1431, 499), (-1483, 531), (-1537, 560), (-1590, 589), (-1644, 619)]]); ax = even(np.vstack([a[:, :2], (-1380, 425), (-1385, 460), west, yard]))
    ax = smooth(ax, 3)
    for _ in range(4):  # pull the axis to the middle of the outline
        n = normals(ax); mid = ax.copy(); w = np.full((len(ax), 2), 5.2)
        for i, (p, u) in enumerate(zip(ax, n)):
            c = LineString([p - u * 14, p + u * 14]).intersection(park); c = [g for g in shapely.get_parts(c) if g.length > 4]
            if not c: continue
            c = min(c, key=lambda g: g.distance(Point(p))); t = sorted((np.array(q) - p) @ u for q in (c.coords[0], c.coords[-1])); w[i] = -t[0], t[1]
            if t[1] - t[0] < 17: mid[i] = p + u * (t[0] + t[1]) / 2
        ax = even(smooth(mid, 2.5))
    n = normals(ax); L = LineString(ax); s = np.r_[0, np.cumsum(np.hypot(*np.diff(ax, axis=0).T))]; w = np.full((len(ax), 2), 5.2)
    for i, (p, u) in enumerate(zip(ax, n)):
        c = [g for g in shapely.get_parts(LineString([p - u * 16, p + u * 16]).intersection(park)) if g.length > 3 and g.distance(Point(p)) < 2]
        if c: t = [(np.array(q) - p) @ u for q in (c[0].coords[0], c[0].coords[-1])]; w[i] = -min(t), max(t)
    k = s > 1590; w[k] = np.maximum(w[k], 5.2); w[:, 1] = np.maximum(w[:, 1], 7.6 * np.exp(-((s - 1614) / 17) ** 4))  # the park's outline stops in the bend at 30th Street
    ps = np.array([L.project(Point(q[:2])) for q in m]); far = np.array([L.distance(Point(q[:2])) for q in m]); q = np.argsort(ps); q = q[far[q] < 9]; y = np.interp(s, ps[q], m[q, 2]); y = smooth(y[:, None], 4)[:, 0]; miss = np.abs(np.interp(ps[q], s, y) - m[q, 2])
    print("axis", round(s[-1]), "m, points", len(q), "worst height miss", miss.max().round(2), "width", np.percentile(w.sum(1), [0, 10, 50, 90, 100]).round(1))
    strip = Polygon(np.vstack([ax - n * w[:, :1], (ax + n * w[:, 1:])[::-1]])).buffer(0); rest = [g for g in shapely.get_parts(park.difference(strip.buffer(.3))) if g.area > 6]; print("strip covers", round(strip.intersection(park).area), "of", round(park.area), "outside:", [(round(g.area), tuple(np.round(g.centroid.coords[0]).astype(int).tolist())) for g in rest])
    D = np.load(WORK / "dem.npy"); dm = json.loads((WORK / "dem.json").read_text()); g = D[((dm["y1"] - ax[:, 1]) / 2).astype(int), ((ax[:, 0] - dm["x0"]) / 2).astype(int)]
    roads = [r for r in (loc(geo(d)) for d in rows("roadbed")) if r.intersects(strip)]; R = shapely.union_all([shapely.make_valid(r) for r in roads]); st = np.array([R.intersects(LineString([p - u * 4, p + u * 4])) for p, u in zip(ax, n)])
    runs = lambda f: [(int(a), int(b)) for a, b in zip(np.flatnonzero(np.diff(np.r_[0, f, 0]) == 1), np.flatnonzero(np.diff(np.r_[0, f, 0]) == -1) - 1)]; C = [(a, b) for a, b in runs(st.astype(int)) if b > a]; print("streets below", [(round(s[a]), round(s[b] - s[a])) for a, b in C]); print("clearance", np.round([y[(a + b) // 2] - g[(a + b) // 2] for a, b in C], 1))
    # walkway: mapped paths widened, joined where they nearly touch; the rest of the deck is planted
    A = shapely.union_all([strip, park]).buffer(.05); P = []
    for f in foot + [q for q in ways if q["id"] in (1239197076,)]:
        l = LineString(f["p"]) if len(f["p"]) > 1 else None
        if l is not None and l.intersects(A): P.append(l.buffer(1.9 if f["t"].get("bridge") == "viaduct" or l.length > 60 else 1.35, cap_style="square"))
    walk = shapely.union_all(P).buffer(.6).buffer(-.6).intersection(A.buffer(-.55)); walk = shapely.union_all([q for q in shapely.get_parts(walk) if q.area > 6]).simplify(.08); bed = shapely.union_all([q for q in shapely.get_parts(A.buffer(-.55).difference(walk)) if q.area > 1.5 and q.buffer(-.3).area > .2]).simplify(.08); print("walkway", round(walk.area), "planted", round(bed.area))
    # buildings above the deck: the clear height under them is not surveyed, see README
    V = np.load(WORK / "buildings.npz"); B = json.loads((WORK / "buildings.json").read_text()); over = []
    for b in OVER:
        v = V["V"][V["vo"][b]:V["vo"][b + 1]]; t = v[V["I"][V["io"][b]:V["io"][b + 1]].reshape(-1, 3)]; up = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] / 2; hi = t[(up > .05) & (t[:, :, 2].min(1) > 13)]; F = shapely.union_all([Polygon(q[:, :2]).buffer(.02) for q in hi]); f = np.array([F.intersects(LineString([p - u * 3, p + u * 3])) for p, u in zip(ax, n)]).astype(int)
        for a, e in runs(f): over.append([b, a, e]); print("under", b, B[b]["a"], "from", round(s[a]), "to", round(s[e]), "roof", hi[:, :, 2].max().round(1))
    stairs = [dict(id=q["id"], p=q["p"], lift=q["t"]["highway"] == "elevator") for q in ways if q["t"].get("highway") in ("steps", "elevator") and LineString(q["p"]).distance(A) < 3 and q["t"].get("layer") != "-2"]
    ring = lambda G: [[[round(c, 2) for x, y_ in r.coords[:-1] for c in (x, -y_)] for r in (q.exterior, *q.interiors)] for q in shapely.get_parts(G) if q.area > .5]; f = lambda a, d=2: np.round(a, d).tolist()
    v = V["V"][V["vo"][STANDARD]:V["vo"][STANDARD + 1]]; t = v[V["I"][V["io"][STANDARD]:V["io"][STANDARD + 1]].reshape(-1, 3)]; up = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]) > .1; F = max(shapely.get_parts(shapely.union_all([Polygon(q[:, :2]).buffer(.03) for q in t[up & (t[:, :, 2].min(1) > 30)]])), key=lambda q: q.area).simplify(.3)
    out = dict(standard=[round(float(c), 2) for a, b in F.exterior.coords[:-1] for c in (a, -b)], plinth=8.5, under=UNDER, step=float(s[1]), x=f(ax[:, 0]), z=f(-ax[:, 1]), l=f(w[:, 0]), r=f(w[:, 1]), y=f(y), g=f(g), streets=C, over=over, stairs=[dict(id=q["id"], lift=q["lift"], p=[[x, round(-y_, 2)] for x, y_ in q["p"]]) for q in stairs], walk=ring(walk), bed=ring(bed)); (ROOT / "src/highline.json").write_text(json.dumps(out, separators=(",", ":"))); print("written", (ROOT / "src/highline.json").stat().st_size // 1024, "KB,", len(stairs), "stairs")
# --- openings in the buildings the line runs through (export_raw.py) ---
STANDARD, UNDER, LOW = 1062, 17.5, {32072: 8.6, 26705: 8.5}  # The Standard's tower hangs over the park (its underside scaled from a photograph); two garages below the deck reach through it in the survey
def carve(v, n, d, i, region, z0, z1):
    """Take region x [z0, z1] out of a building's triangles. New corners get their normal and facade coordinates by interpolation."""
    V, N_, D_, I = [v], [n], [d], []; base = len(v); shapely.prepare(region)
    for t in np.asarray(i).reshape(-1, 3):
        q = v[t].astype("f8"); lo, hi = q[:, 2].min(), q[:, 2].max(); a = np.cross(q[1] - q[0], q[2] - q[0]); l = np.linalg.norm(a)
        if l < 1e-6 or hi <= z0 + .01 or lo >= z1 - .01 or not region.intersects(LineString(q[[0, 1, 2, 0], :2])) and not region.contains(Point(q[:, :2].mean(0))): I.append(t); continue
        wall = abs(a[2]) < .05 * l
        if wall:
            e = np.array([-a[1], a[0]]) / np.hypot(a[0], a[1]); o = q[0, :2]; uv = np.column_stack([(q[:, :2] - o) @ e, q[:, 2]]); u0, u1 = uv[:, 0].min(), uv[:, 0].max(); g = shapely.intersection(LineString([o + e * u0, o + e * u1]), region); hole = []
            for s in shapely.get_parts(g):
                if s.geom_type == "LineString" and s.length > .02: c = (np.array(s.coords) - o) @ e; hole.append(shapely.box(c.min(), z0, c.max(), z1))
            if not hole: I.append(t); continue
            hole = shapely.union_all(hole)
        else: uv = q[:, :2]; hole = region
        T_ = Polygon(uv); r = T_.difference(hole)
        if T_.area - r.area < 1e-4: I.append(t); continue
        M = np.linalg.inv(np.column_stack([uv, np.ones(3)]).T)
        for p in shapely.get_parts(r):
            if p.geom_type != "Polygon" or p.area < .003: continue
            for k in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
                c = np.array(k.exterior.coords)[:3]; w = (M @ np.column_stack([c, np.ones(3)]).T).T; x = w @ q
                if np.cross(x[1] - x[0], x[2] - x[0]) @ a < 0: w, x = w[::-1], x[::-1]
                V.append(x); N_.append(w @ n[t]); D_.append(w @ d[t]); I.append([base, base + 1, base + 2]); base += 3
    return np.vstack(V), np.vstack(N_), np.vstack(D_), np.array(I).ravel()
def openings():
    """[building, region, from, to]: what has to go so that one can walk through."""
    J = json.loads((ROOT / "src/highline.json").read_text()); x, y = np.array(J["x"]), -np.array(J["z"]); p = np.column_stack([x, y]); n = normals(p); l, r, h = (np.array(J[k]) for k in "lry"); out = []
    for b in OVER[1:]:
        k = [i for q, a, e in J["over"] if q == b for i in range(max(0, a - 6), min(len(p), e + 7))] or [i for i in range(len(p)) if 185 < i < 235]; k = sorted(set(k)); parts = [Polygon([p[i] - n[i] * (l[i] + .1), p[j] - n[j] * (l[j] + .1), p[j] + n[j] * (r[j] + .1), p[i] + n[i] * (r[i] + .1)]).buffer(.01) for i, j in zip(k, k[1:]) if j == i + 1]; out.append((b, shapely.union_all(parts), float(h[k].mean()) - .6, float(h[k].mean()) + 5.2))
    out.append((STANDARD, Polygon(np.array(J["standard"]).reshape(-1, 2) * [1, -1]).buffer(.4, join_style="mitre"), J["plinth"], UNDER)); return out
if __name__ == "__main__": main()
