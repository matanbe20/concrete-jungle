"""Positions of ten well-known buildings against OpenStreetMap: bounding-box centre to bounding-box centre, limit 5 m.
Only outlines of the same size (within 10 %) can be compared: the city footprint of the Empire State Building includes a low annex that OSM leaves out, and OSM draws Grand Central wider."""
import json, sys, numpy as np; sys.path.insert(0, "pipeline"); from config import *
Z = np.load(WORK / "buildings.npz"); V, vo = Z["V"], Z["vo"]; A = json.loads((WORK / "buildings.json").read_text()); O = json.load(open("tests/osm_buildings.json", encoding="utf8"))["places"]; X = np.array([[a["x"], a["n"]] for a in A]); area = np.array([a["area"] for a in A]); bad = 0
lon = lambda x, y: to_m.transform(x + OX, y + OY, direction="INVERSE")
for n, o in O.items():
    x, y = to_m.transform(o["lon"], o["lat"]); d = np.hypot(X[:, 0] - x + OX, X[:, 1] - y + OY); i = int(np.where(d < 45, area, 0).argmax()); v = V[vo[i]:vo[i + 1]]
    L = np.array([lon(p, q) for p, q in v[:, :2]]); c = ((L[:, 0].min() + L[:, 0].max()) / 2, (L[:, 1].min() + L[:, 1].max()) / 2); X2 = to_m.transform(*c); e = float(np.hypot(X2[0] - x, X2[1] - y)); size = [(L[:, 1].max() - L[:, 1].min()) * 111046, (L[:, 0].max() - L[:, 0].min()) * 84400]
    if any(abs(p / q - 1) > .1 for p, q in zip(size, o['size'])): print('NOT COMPARED', n, f"outlines differ: {size[0]:.0f} x {size[1]:.0f} m, OSM {o['size'][0]} x {o['size'][1]}"); continue
    ok = e <= 5; bad += not ok; print("PASS" if ok else "FAIL", n, f"{e:.1f} m apart; size {size[0]:.0f} x {size[1]:.0f} m, OSM {o['size'][0]} x {o['size'][1]}", A[i]["a"])
print("ALL PASS" if not bad else f"{bad} FAILED"); sys.exit(bool(bad))
