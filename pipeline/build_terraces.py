"""Trees on the stepped terraces of Trump Tower: one every few metres on each surveyed setback. Writes src/terraces.json [east, north, height NAVD88]."""
import json, numpy as np, shapely
from pathlib import Path
from config import *
A = json.loads((WORK / "buildings.json").read_text()); Z = np.load(WORK / "buildings.npz"); i = next(k for k, a in enumerate(A) if a["bin"] == 1035794); a = A[i]; T = Z["V"][Z["I"][Z["io"][i]:Z["io"][i + 1]].reshape(-1, 3).astype(int) + Z["vo"][i]].astype("f8"); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); up = n[:, 2] > .9 * np.maximum(L, 1e-9); lev = {}; out = []
for t in T[up]: lev.setdefault(round(float(t[:, 2].mean() - a["g"]), 1), []).append(shapely.Polygon(t[:, :2]))
for h, P in sorted(lev.items()):
    g = shapely.union_all(P).buffer(.05); r = g.buffer(-.75)
    if h > 60 or g.area < 20 or r.is_empty: continue
    b = r.bounds; got = []; c, s = .8757, .483
    for u in np.arange(-60, 60, .5):
        for v in np.arange(-60, 60, .5):
            p = np.array([a["x"] + u * c + v * s, a["n"] - u * s + v * c])
            if r.contains(shapely.Point(p)) and all(np.hypot(*(p - q)) > 3.4 for q in got): got.append(p)
    out += [[round(float(p[0]), 2), round(float(p[1]), 2), round(h + a["g"], 2)] for p in got]; print(h, round(g.area), len(got))
Path("src/terraces.json").write_text(json.dumps(out)); print(len(out))
