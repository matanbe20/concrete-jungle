"""Rowhouses: known rows are recognised and known tenements are not; stoops stand at houses, off the roadway and clear of each other; people have room to pass; the crowd's paths keep off them."""
import json, pickle, sys, numpy as np, shapely
from pathlib import Path
from shapely import STRtree
sys.path.insert(0, str(Path(__file__).parents[1] / "pipeline")); from config import *
bad = 0
def ok(n, v, m=""):
    global bad; print("PASS" if v else "FAIL", n, m); bad += not v
B = json.loads((WORK / "buildings.json").read_text()); by = {b["a"]: b["st"] for b in B}
row = ["305 WEST 76 STREET", "249 WEST 76 STREET", "58 WEST 70 STREET", "20 WEST 71 STREET", "144 WEST 70 STREET", "119 WEST 78 STREET", "45 WEST 73 STREET", "19 WEST 76 STREET"]
known = [a for a in row if a in by]; ok("houses of known rows are rowhouses", len(known) >= 6 and all(by[a] == 0 for a in known), f"{sum(by[a] == 0 for a in known)} of {len(known)}")
ok("the Tenement Museum's building, 97 Orchard Street, is a tenement", by.get("97 ORCHARD STREET") == 1, by.get("97 ORCHARD STREET"))
q = np.load(WORK / "stoops.npy"); P = shapely.polygons(q); S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); n = q[:, 3] - q[:, 0]; L = np.hypot(*n.T); foot = (q[:, 2] + q[:, 3]) / 2; u = n / L[:, None]
hit = lambda p: len(np.unique(STRtree(S["road"][1]).query(shapely.points(p), predicate="within")[0])); ok("thousands of stoops", len(q) > 5000, len(q)); ok("none reaches the roadway", hit(foot) == 0, hit(foot)); r = hit(foot + u * 1.4); ok("at least 1.4 m of pavement left before nearly all", r < len(q) * .02, f"{r} narrower")
T = STRtree(shapely.buffer(P, -.06)); a, b = T.query(T.geometries, predicate="intersects"); k = a < b; ok("hardly any overlap each other", k.sum() < len(q) * .01, int(k.sum()))
D = np.load(WORK / "details.npy"); y = D[D[:, 0] == 25]; ok("one door for every stoop, and no more", 0 <= len(y) - (D[:, 0] == 24).sum() < len(y) * .3 and (D[:, 0] == 24).sum() == len(q), f"{len(y)} doors")
w = json.loads((WORK / "walks.json").read_text()); X = []
for t, v in w.items():
    G = json.loads((WORK / "tiles" / f"{t}.json").read_text())
    for i, rs in v["wk"].items():
        p = np.array(G[int(i)]["p"], "f8"); d = np.diff(p, axis=0); l = np.hypot(*d.T); s = np.r_[0, np.cumsum(l)]
        for f, a, r in rs:
            m = len(r) // 2; z = (a + np.arange(m) * 3.0); j = np.clip(np.searchsorted(s, z, "right") - 1, 0, len(l) - 1); e = d[j] / l[j, None]; o = np.array(r).reshape(-1, 2).mean(1) / 10; X.append(p[j] + e * (z - s[j])[:, None] + np.column_stack([-e[:, 1], e[:, 0]]) * -o[:, None])
X = np.concatenate(X); h = len(np.unique(STRtree(shapely.buffer(P, -.2)).query(shapely.points(X), predicate="within")[0])); ok("the crowd's paths keep off the stoops", h < len(X) * .002, f"{h} of {len(X)} points")
sys.exit(bad > 0)
