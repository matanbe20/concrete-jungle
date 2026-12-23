"""Bethesda Terrace and Bow Bridge in Central Park. Positions from OpenStreetMap (pipeline/lake_osm.py), levels from the lidar terrain; src/bethesda.js draws what stands in the opening left here.
Frame: a to the right when looking at the lake, b toward the lake, round the middle of the fountain; the axis is that of the arcade.
Run: uv run python pipeline/bethesda.py  -> src/bethesda.json"""
import json, numpy as np, shapely
from config import *
C, X, R = np.array([1251.6, 2874.5]), np.array([.2559, .9667]), np.array([.9667, -.2559]); TILE = (2, 5); LOW, TOP = 17.35, 23.35; TERRACE, MALL = 44073, 44620
W, E_, FRONT, ROAD, FOOT = -25.9, 21.2, -52., -67.6, -40.; HALL = (-13.7, 8.8); LEFT, RIGHT = (-25.3, -14.5), (10.2, 21.); SOUTH = (-9.6, 5.4, -103.5, -79.6)
at = lambda a, b: C + np.multiply.outer(a, R) + np.multiply.outer(b, X)
def ab(x, y): d = np.column_stack([x, y]) - C; return d @ R, d @ X
def poly(L): return shapely.Polygon([at(a, b) for a, b in L])
def rect(a0, a1, b0, b1): return poly([(a0, b0), (a1, b0), (a1, b1), (a0, b1)])
def plaza():
    """The brick floor by the lake: straight below the terrace, round about the fountain, wide along the shore."""
    return shapely.unary_union([rect(-27, 25, FOOT, -18), shapely.Point(C).buffer(25.6, 48), rect(-31, 28, 12, 34)]).buffer(-1.5).buffer(1.5)
def region(): return shapely.unary_union([plaza(), rect(W, E_, ROAD, FOOT + .01), rect(SOUTH[0] - .5, SOUTH[1] + .5, SOUTH[2], SOUTH[3])])
def level(x, y, z):
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8")
    if x.ndim != 1: return z
    k = np.flatnonzero((np.abs(x - C[0]) < 70) & (np.abs(y - C[1]) < 125))
    if not len(k): return z
    a, b = ab(x[k], y[k]); z = np.array(z, "f8"); h = z[k]; r = np.hypot(a, b); flat = ((a > -27) & (a < 25) & (b > FOOT) & (b < -18)) | (r < 25.6) | ((a > -31) & (a < 28) & (b > 12)); h = np.where(flat & (h > LOW - .5), LOW, h)
    in_ = (a > W) & (a < E_) & (b > ROAD) & (b <= FOOT); st = ((a > W) & (a < LEFT[1])) | ((a > RIGHT[0]) & (a < E_)); h = np.where(in_, np.where(b < FRONT, TOP, LOW), h); h = np.where(in_ & st, np.clip(LOW + (FOOT - b) / 17 * (TOP - LOW), LOW, TOP), h); z[k] = h; return z
def lamps(): return np.array([at(a, b) for a, b in ((-25.2, -20), (23.2, -20), (-24.2, -6), (24.2, -6), (-24.2, 9), (24.2, 9), (-14, 24.5), (13, 24.5), (-24.6, -64), (19.9, -64), (-14.6, -62.5), (10.3, -62.5))])  # seen in photographs, not mapped
if __name__ == "__main__":
    from build_tiles import raw_z
    O = {o["id"]: o for o in json.loads((RAW / "lake_osm.json").read_text())}; g = lambda a, b: round(float(raw_z(*at(np.array([a]), np.array([b])).T)[0]), 2)
    L = shapely.unary_union([shapely.Polygon(o["p"]).buffer(0) for o in O.values() if o["k"] == "w" and o["t"].get("natural") == "water" and len(o["p"]) > 60])
    if L.is_empty or L.area < 5000:  # the lake is a relation: take it from the city's own water map, as the tiles do
        import pickle; S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); import build_tiles as bt; bt.S = S; L = bt.clip("lake", shapely.box(TILE[0] * 512, TILE[1] * 512, (TILE[0] + 1) * 512, (TILE[1] + 1) * 512))
    P = shapely.difference(plaza(), L); P = max(shapely.get_parts(P), key=lambda q: q.area); e = np.array(P.exterior.simplify(.12).coords); a, b = ab(*e.T); shore = [bool(L.distance(shapely.Point(m)) < .25) for m in (e[:-1] + e[1:]) / 2]
    F = np.array(O[958635828]["p"]); fr = float(np.hypot(*(F[:-1] - F[:-1].mean(0)).T).mean()); B = np.array(O[580516390]["p"][:-1]); mrr = np.array(shapely.Polygon(B).minimum_rotated_rectangle.exterior.coords)[:4]; k = 0 if np.hypot(*(mrr[1] - mrr[0])) > np.hypot(*(mrr[2] - mrr[1])) else 1; mrr = np.roll(mrr, -k, 0); p, q = (mrr[0] + mrr[3]) / 2, (mrr[1] + mrr[2]) / 2
    out = dict(c=C.tolist(), x=X.tolist(), r=R.tolist(), low=LOW, top=TOP, plaza=np.column_stack([a, b])[:-1].round(2).tolist(), shore=shore, fountain=round(fr, 2), bow=dict(p=p.round(2).tolist(), q=q.round(2).tolist(), w=round(float(np.hypot(*(mrr[3] - mrr[0]))), 2), y=[round(float(raw_z(*np.array([v]).T)[0]), 2) for v in (p, q)]), lake=round(float(np.percentile(raw_z(*np.array(L.representative_point().coords).T), 50)), 2), south=[g(s, -104) for s in (-9, -2, 5)])
    (ROOT / "src/bethesda.json").write_text(json.dumps(out, separators=(",", ":"))); print({k: v for k, v in out.items() if k not in ("plaza", "shore")}, "plaza corners", len(out["plaza"]), "along the shore", sum(shore), "area", round(P.area))
