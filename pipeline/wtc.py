"""World Trade Center site: the two memorial pools as real openings in the plaza, level ground where the terrain survey caught open building pits, and the plaza's mapped trees.
Outlines and trees are OpenStreetMap (ODbL, pipeline/wtc_osm.py); src/wtc.js draws walls, water and parapets."""
import json, numpy as np, shapely
from config import *
W = json.loads((ROOT / "src/wtc.json").read_text()); TILES = ((-5, -9), (-5, -8)); OCULUS, ARTS = 14501, 24556; C = np.array([-2320.7, -4092.])
POOL = [shapely.Polygon(p["outer"]) for p in W["pools"]]; region = lambda: shapely.union_all(POOL); _z = {}
ZONES = [p.buffer(10, join_style="mitre") for p in POOL] + [shapely.Polygon(W["oculus"]).buffer(9), shapely.Polygon([(-2288, -3952), (-2262, -3938), (-2214, -3952), (-2212, -4000), (-2236, -4018), (-2282, -4008)])]  # pools, Oculus, arts centre: surveyed as building pits
def level(x, y, z):
    """Terrain without the pits: inside a zone, what the ground on its edge suggests."""
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8")
    if x.ndim != 1: return z
    for i, g in enumerate(ZONES):
        if i not in _z: shapely.prepare(g); _z[i] = [g, shapely.get_coordinates(shapely.segmentize(g.exterior, 3)), None]
        g, P, h = _z[i]; b = g.bounds; k = np.flatnonzero((x > b[0]) & (x < b[2]) & (y > b[1]) & (y < b[3]))
        if len(k): k = k[shapely.contains_xy(g, x[k], y[k])]
        if not len(k): continue
        if h is None: from build_tiles import raw_z; h = _z[i][2] = raw_z(P[:, 0], P[:, 1])
        w = 1 / ((x[k, None] - P[:, 0]) ** 2 + (y[k, None] - P[:, 1]) ** 2 + .5) ** 1.5; z = np.array(z, "f8"); z[k] = (w * h).sum(1) / w.sum(1)
    return z
A = np.array(W["pools"][0]["outer"]); _d = (A[1] - A[0]) / np.linalg.norm(A[1] - A[0]); FRAME = np.array([_d, [-_d[1], _d[0]]])  # along Liberty Street, along Greenwich Street
SITE = shapely.Polygon(np.array([-2300., -4060.]) + np.array([(-115, -150), (215, -150), (215, 175), (-115, 175)]) @ FRAME)
def paving(left):
    """Everything paved between West, Vesey, Church and Liberty Streets is granite."""
    g = shapely.intersection(left, SITE); return [("granite", g), ("plaza", shapely.difference(left, g))] if not g.is_empty else [("plaza", left)]
def trees(have, b):
    """Mapped trees in the tile b that the city-wide list lacks (x, y, trunk size, kind, height, ground if on a roof): the memorial's swamp white oaks and those of the blocks around it."""
    from scipy.spatial import cKDTree
    T = np.array(json.loads((RAW / "wtc_trees.json").read_text())); T = T[(T[:, 0] >= b[0]) & (T[:, 0] < b[2]) & (T[:, 1] >= b[1]) & (T[:, 1] < b[3])]
    if not len(T): return np.zeros((0, 6))
    T = T[~shapely.contains_xy(region().buffer(1), T[:, 0], T[:, 1])]; T = T[cKDTree(have[:, :2]).query(T)[0] > 2]; n = np.arange(len(T)); top = np.zeros(len(T))
    Z = np.load(WORK / "buildings.npz"); V, I, vo, io = (Z[k] for k in ("V", "I", "vo", "io")); R = json.loads((WORK / "buildings.json").read_text())  # Liberty Park and its neighbours are roofs: their trees stand on top
    for i, a in enumerate(R):
        if abs(a["x"] - T[:, 0]).min() > 90 or abs(a["n"] - T[:, 1]).min() > 90: continue
        v = V[vo[i]:vo[i + 1]].astype("f8"); t = v[I[io[i]:io[i + 1]].reshape(-1, 3)]; k = np.flatnonzero((T[:, 0] > v[:, 0].min()) & (T[:, 0] < v[:, 0].max()) & (T[:, 1] > v[:, 1].min()) & (T[:, 1] < v[:, 1].max()))
        if not len(k): continue
        f = shapely.polygons(t[:, :, :2]); q = shapely.area(f) > .05; f, t = f[q], t[q]
        for j in k:
            h = np.flatnonzero(shapely.contains_xy(f, *T[j]))
            if len(h): top[j] = max(top[j], t[h][:, :, 2].max(1).max())
    keep = (top == 0) | (top < 16); return np.column_stack([T, np.full(len(T), 9.), np.full(len(T), 1.), 9.5 + n * 7 % 5 * .6, top])[keep]
def rim(): return shapely.difference(region().buffer(6, join_style="mitre"), region())  # walk round the pools: the map runs its lawns under the parapets
if __name__ == "__main__":
    from build_tiles import S as _, Z, setup
    import build_tiles, pickle; build_tiles.S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); L = np.array(json.loads((RAW / "wtc_lamps.json").read_text())); road = build_tiles.S["road"][0]; k = shapely.contains_xy(SITE, L[:, 0], L[:, 1]) & ~shapely.contains_xy(region().buffer(1), L[:, 0], L[:, 1]); L = L[k]
    near = np.unique(road.query(shapely.points(L), predicate="dwithin", distance=2.2)[0]); L = np.delete(L, near, 0)
    # the map has no lamps on the memorial itself: posts at regular spacing between the trees, clear of roads, pools and buildings
    T = np.array(json.loads((RAW / "wtc_trees.json").read_text())); B = np.load(WORK / "buildings.npz"); F = [shapely.MultiPoint(B["V"][B["vo"][i]:B["vo"][i + 1], :2]).convex_hull for i in (14209, 40838, OCULUS, ARTS)]
    P = np.array([(a, b) for a in np.arange(-84, 80, 11.) for b in np.arange(-120, 120, 12.)]) @ FRAME + C; P = P[shapely.contains_xy(SITE, P[:, 0], P[:, 1]) & ~shapely.contains_xy(shapely.union_all([region().buffer(4.5), *[f.buffer(3) for f in F]]), P[:, 0], P[:, 1])]; P = np.delete(P, np.unique(road.query(shapely.points(P), predicate="dwithin", distance=4)[0]), 0)
    from scipy.spatial import cKDTree
    d, i = cKDTree(T).query(P); q = d < 2.2; P[q] += (P[q] - T[i[q]]) / np.maximum(d[q], .05)[:, None] * (2.2 - d[q])[:, None]; print("posts by rule", len(P)); L = np.vstack([L, P]); z = Z(L[:, 0], L[:, 1]) + .15; W["lamps"] = np.column_stack([L, z]).round(2).tolist(); (ROOT / "src/wtc.json").write_text(json.dumps(W, separators=(",", ":"))); print("plaza lamps", len(L))
