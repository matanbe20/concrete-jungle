"""Street doors of tenements and prewar blocks: nearly every one has a single door, on its own street wall, at pavement height, off the roadway; known buildings have theirs."""
import json, pickle, sys, numpy as np, shapely
from pathlib import Path
from shapely import STRtree
sys.path.insert(0, str(Path(__file__).parents[1] / "pipeline")); from config import *
bad = 0
def ok(n, v, m=""):
    global bad; print("PASS" if v else "FAIL", n, m); bad += not v
B = json.loads((WORK / "buildings.json").read_text()); D = np.load(WORK / "details.npy"); S = pickle.load(open(WORK / "tiles_state.pkl", "rb"))
T, P = D[np.isin(D[:, 0], [31, 32])], D[D[:, 0] == 33]; A = np.concatenate([T, P]); xy = A[:, 1:3]; out = np.column_stack([np.sin(A[:, 4]), -np.cos(A[:, 4])])
ok("most tenements have a street door", len(T) > 15000, f"{len(T)} of {sum(b['st'] == 1 for b in B)}"); ok("most prewar blocks have a portal", len(P) > 2700, f"{len(P)} of {sum(b['st'] == 2 for b in B)}")
hit = lambda p: len(np.unique(STRtree(S["road"][1]).query(shapely.points(p), predicate="within")[0])); r = hit(xy + out * .6); ok("doors open on the pavement, not the roadway", r < len(A) * .005, r)
a, b = STRtree(shapely.points(xy)).query(shapely.points(xy), predicate="dwithin", distance=1.2); k = int((a < b).sum()); ok("hardly any two doors share a spot", k < len(A) * .01, k)
st = D[D[:, 0] == 24]; q = STRtree(shapely.points(st[:, 1:3])).query(shapely.points(xy), predicate="dwithin", distance=1.6)[0]; ok("clear of the stoops next door", len(np.unique(q)) < len(A) * .01, len(np.unique(q)))
by = {b["a"]: b for b in B}
for name, L in (("97 ORCHARD STREET", T), ("103 ORCHARD STREET", T), ("450 WEST END AVENUE", P), ("740 PARK AVENUE", P)):
    if name in by: b = by[name]; d = np.hypot(L[:, 1] - b["x"], L[:, 2] - b["n"]).min(); ok(f"{name} has its door", d < 45 or b["st"] not in (1, 2), f"{d:.0f} m from its middle, style {b['st']}")
    else: print("not in the table:", name)
sys.exit(bad > 0)
