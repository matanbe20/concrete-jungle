"""Belvedere Castle on Vista Rock. Outlines of the blocks, turret, pavilions, walls and stairs from OpenStreetMap (pipeline/lake_osm.py), heights from the city's 3D model; src/belvedere.js draws it.
Run: uv run python pipeline/belvedere.py  -> src/belvedere.json"""
import json, numpy as np, shapely
from config import *
CASTLE, TILE, D = 27198, (2, 6), 42.45  # surveyed building, tile, level of the main deck
_o = None
def O():
    global _o
    if _o is None: _o = {o["id"]: o for o in json.loads((RAW / "lake_osm.json").read_text())}
    return _o
P = lambda i: np.array(O()[i]["p"], "f8")
def deck(): return shapely.Polygon(P(278363053)).buffer(0)
def body(): return shapely.Polygon(P(278363023)).buffer(0)
def vista(): return shapely.Polygon(P(387216152)).buffer(0)
def region(): return shapely.union(deck(), body())
# the flights from the deck: top, foot, steps, half width
FLIGHTS = [(44225623, True, 19, 1.35), (1317000459, False, 10, 1.1), (429887448, True, 6, 1.9)]
def flights():
    from build_tiles import raw_z
    out = []
    for i, up, n, w in FLIGHTS:
        p = P(i); a, b = (p[-1], p[0]) if up else (p[0], p[-1]); d = (b - a) / np.hypot(*(b - a)); z = float(raw_z(*(b + d * .4)[:, None])[0]); out.append((a, b, n, w, min(z, D - .9)))
    return out
_f = None
def level(x, y, z):
    """Things standing on the deck stand at its level."""
    global _f
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8")
    if x.ndim != 1 or not len(x) or x.max() < 1380 or x.min() > 1425 or y.max() < 3415 or y.min() > 3465: return z
    if _f is None: _f = region().buffer(-.05); shapely.prepare(_f)
    return np.where(shapely.contains_xy(_f, x, y), D, z)
def ramp(f):
    a, b, n, w, zb = f; L = np.hypot(*(b - a)); d = (b - a) / L; o = np.array([d[1], -d[0]]) * (w + .1); return shapely.Polygon([a - o, a + o, b + o, b - o]), lambda x, y: D + (zb - D) * np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / L, 0, 1) + .15
def footprint(): return shapely.union_all([region(), *[ramp(f)[0] for f in flights()]])
def build(m):
    m.poly(region(), "esplanade", lambda x, y: np.full(len(x), D + .15))
    for f in flights(): p, z = ramp(f); m.poly(shapely.difference(p, region()), "esplanade", z)
def rockground(up):
    """Ground under the outcrop below the walls: the lidar's, not the deck's."""
    from build_tiles import raw_z
    return lambda x, y: np.minimum(up(x, y), raw_z(x, y) + .15)
def walls():
    """Parapets as chains of points, open where the stairs come up."""
    c = P(1317000452); k = next(i for i in range(len(c) - 1) if np.hypot(*(c[i] - [1392.3, 3447.1])) < .3); a = P(1317000455); S = np.array([1398., 3428.]); u = np.array([1394.3, 3430.]); v = np.array([1401.8, 3425.8]); d = (v - u) / np.hypot(*(v - u))
    return [c[:k + 1], np.vstack([c[k + 2:], S - d * 2]), np.vstack([S + d * 2, P(1317000454)]), a]
def lamps(): return np.array([[1406.2, 3432.6], [1411.6, 3428.4], [1403.4, 3440.4], [1396.6, 3434.4], [1395.2, 3443.4]])  # seen in photographs, not mapped
def solid():
    B = [(P(i)[:-1], 34, h) for i, h in ((1317000456, 51), (1317000457, 47.6), (1317000458, 56))]
    for w in walls():
        for a, b in zip(w[:-1], w[1:]):
            L = np.hypot(*(b - a))
            if L > .2: n = np.array([b[1] - a[1], a[0] - b[0]]) / L * .22; B.append((np.array([a - n, b - n, b + n, a + n]), 38, D + 1.2))
    import duffy; return duffy.block([([tuple(q) for q in p], lo, hi) for p, lo, hi in B])
if __name__ == "__main__":
    r = lambda a: np.round(np.asarray(a, "f8"), 2).tolist(); t = P(1317000458)[:-1]
    out = dict(deck=round(D + .15, 2), block=r(P(1317000456)[:-1]), wing=r(P(1317000457)[:-1]), stair=r(P(1317000451)[:-1]), turret=[*r(shapely.Polygon(t).centroid.coords[0]), round(float((shapely.Polygon(t).area / np.pi) ** .5), 2)],
        pavilion=r(P(1317000449)[:-1]), west=r(P(1317000450)[:-1]), tower=r(P(1317000448)[:-1]), walls=[r(w) for w in walls()], fence=r(P(1317000453)), flights=[dict(a=r(a), b=r(b), n=n, w=w, y=round(z + .15, 2)) for a, b, n, w, z in flights()])
    (ROOT / "src/belvedere.json").write_text(json.dumps(out, separators=(",", ":"))); print({k: v for k, v in out.items() if k in ("deck", "turret", "flights")}, [len(w) for w in out["walls"]])
