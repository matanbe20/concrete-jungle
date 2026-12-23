"""Subway stairs against the MTA's surveyed entrances, the roadways and the buildings, in the city's own projection."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "pipeline"))
import numpy as np, pickle, shapely, subway
from scipy.spatial import cKDTree
from config import *
R = subway.rows(); M = [m for m in json.loads((RAW / "mta_entrances.json").read_text()) if m["entrance_type"].startswith(("Stair", "Escalator"))]; bad = 0
def ok(n, v, t=""):
    global bad; print("PASS" if v else "FAIL", n, t); bad += not v
Q = np.column_stack(to_m.transform([float(m["entrance_longitude"]) for m in M], [float(m["entrance_latitude"]) for m in M])) - (OX, OY)
d, j = cKDTree(Q).query(np.array([r[:2] for r in R])); f = np.array([subway.quad(r).distance(shapely.Point(*Q[k])) for r, k in zip(R, j)]); o = cKDTree([e["p"] for e in json.loads((RAW / "subway_osm.json").read_text())["ent"]]).query(np.array([r[:2] for r in R]))[0]
say = lambda v: f"median {np.median(v):.1f}, 95 % {np.percentile(v, 95):.1f}, worst {v.max():.1f} m, over 5 m: {int((v > 5).sum())} of {len(v)}"
ok("the opening within 5 m of the MTA's point for 99 %", (f <= 5).mean() >= .99, say(f)); print("     (top step to the MTA's point, which often marks the lower end of the flight:", say(d) + ")")
ok("top step within 5 m of OpenStreetMap's entrance for 99 %", (o <= 5).mean() >= .99, say(o))
S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); T, G = S["road"]; q = [subway.quad(r) for r in R]; n = sum(shapely.union_all(G[T.query(g, predicate="intersects")]).intersection(g).area > .05 for g in q if len(T.query(g, predicate="intersects")))
ok("no opening in a roadway", n == 0, n); t = shapely.STRtree(q); a, b = t.query(q, predicate="intersects"); ok("no two openings overlap", (a == b).all()); ok("no stairs across a steep bank", max(abs(r[5] - r[6]) for r in R) <= .92, round(max(abs(r[5] - r[6]) for r in R), 2)); sys.exit(bad > 0)
