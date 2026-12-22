"""Accuracy: heights within 2 % and positions within 5 m of published / independent values. Run: python tests/test_accuracy.py"""
import gzip, json, sys, numpy as np, shapely
sys.path.insert(0, "pipeline")
from config import *
A = json.loads((WORK / "buildings.json").read_text()); by = {a["bin"]: (i, a) for i, a in enumerate(A)}; Z = np.load(WORK / "buildings.npz"); V, vo = Z["V"], Z["vo"]
def loc(c): c = np.asarray(c); return np.column_stack(to_m.transform(c[:, 0], c[:, 1])) - (OX, OY)
# independent position reference: OSM / Overture outlines of the same landmarks
import pyarrow.parquet as pq
t = pq.read_table(RAW / "ov_buildings.parquet", columns=["wkb"]); G = shapely.from_wkb(np.array(t["wkb"].to_pylist(), object)); T = shapely.STRtree(G)
fail = 0
for l in json.load(open("tests/landmarks.json"))["landmarks"]:
    i, a = by[l["bin"]]; v = V[vo[i]:vo[i + 1]]; h = v[:, 2].max() - a["g"]; dh = h / l["h"] - 1
    # 'from' = height above which outlines are compared: skips the podium / plaza steps that only one source includes
    lo, hi = l.get("from", 0), l.get("from", 0) + 12
    q_ = v[:, 2] - a['g']; k_ = ((q_ >= lo) & (q_ <= l.get('to', 1e9))) if lo else (q_ < 12); hull = shapely.convex_hull(shapely.multipoints(v[k_ if k_.any() else slice(None)][:, :2]))
    whole = shapely.convex_hull(shapely.multipoints(v[:, :2])); d = whole.distance(shapely.Point(loc([(l['lon'], l['lat'])])[0]))
    c = shapely.Point(to_ll.transform(a["x"] + OX, a["n"] + OY)); best = 1e9
    for k in T.query(shapely.transform(hull, lambda c: np.column_stack(to_ll.transform(c[:, 0] + OX, c[:, 1] + OY))), predicate="intersects"):
        q = shapely.convex_hull(shapely.transform(G[k], loc)); best = min(best, float(np.median(np.abs(np.array(q.bounds) - np.array(hull.bounds)))))
    if l.get("outline") == "city":   # shape taken from OSM, so the independent reference is the surveyed city lot footprint: tower must sit inside it
        F = [shapely.transform(shapely.geometry.shape(json.loads(x)["geometry"]), lambda c: loc(c[:, :2])) for x in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8") if any(f'"bin":"{b}"' in x for b in [l["bin"], *a["also"]])]
        F = shapely.unary_union(F); best = max(F.distance(shapely.Point(p)) for p in np.asarray(hull.exterior.coords))
    ok = abs(dh) <= .02 and d <= 5 and best <= 5; fail += not ok
    print(f'{"PASS" if ok else "FAIL"} {l["name"]:24s} height {h:6.1f} vs {l["h"]:6.1f} m ({dh*100:+.2f}%)  published point to building {d:.1f} m  outline edges vs independent source {best:.1f} m')
# tower width: a full-height slab over the whole lot must fail even when its height is right (published floor-plate sizes)
for b, n, side in ((1088817, "432 Park Avenue", 28.5), (1023728, "111 West 57th Street", 18.3)):
    i, a = by[b]; v = V[vo[i]:vo[i + 1]]; u = v[v[:, 2] > a["g"] + a["h"] * .8][:, :2]; r = np.asarray(shapely.minimum_rotated_rectangle(shapely.multipoints(u)).exterior.coords); w = min((np.hypot(*(r[1] - r[0])), np.hypot(*(r[2] - r[1]))), key=lambda w: abs(w - side))
    ok = abs(w - side) < 1.5; fail += not ok; print("PASS" if ok else "FAIL", n, f"upper tower width {w:.1f} m vs {side} m")
print("FAILED" if fail else "ALL PASS", fail); sys.exit(bool(fail))
