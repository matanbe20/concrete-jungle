"""Street signs stand at the right crossings: signs vs. OpenStreetMap traffic-signal nodes (a source the signs are not made from)."""
import json, sys, numpy as np
sys.path.insert(0, "pipeline")
from config import *
K = [("5 Av", "E 42 St", 40.75348, -73.98088), ("7 Av", "W 47 St", 40.75922, -73.98462), ("5 Av", "E 50 St", 40.75854, -73.97721), ("Broadway", "Wall St", 40.70777, -74.01172), ("Broadway", "W 72 St", 40.77879, -73.98205), ("Lexington Av", "E 86 St", 40.77951, -73.95558), ("Broadway", "Canal St", 40.7194, -74.00188), ("Bleecker St", "MacDougal St", 40.72917, -74.00119), ("1 Av", "E 14 St", 40.73135, -73.98256), ("8 Av", "W 23 St", 40.74531, -73.99847)]
D = json.loads((OUT / "signs.json").read_text(encoding="utf8")); N = D["names"]; S = [s for L in D["tiles"].values() for s in L]; bad = 0
for a, b, la, lo in K:
    x, y = to_m.transform(lo, la); q = [np.hypot(s[0] - x + OX, s[1] - y + OY) for s in S if {N[s[4]], N[s[7]]} == {a, b}]; d = min(q, default=1e9); ok = d < 30; bad += not ok; print("PASS" if ok else "FAIL", f"{a} & {b}: {len(q)} signs, nearest {d:.0f} m from the crossing")
print("FAILED" if bad else "ALL PASS"); sys.exit(bool(bad))
