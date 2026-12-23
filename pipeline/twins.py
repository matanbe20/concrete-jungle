"""Buildings the footprint record lists twice. Some lots have a second footprint that carries the height of the tower beside it (the Winter Garden at 197 m, for one), while the
3D survey already shows what really stands there as part of that tower. Such second blocks are taken out: flattened below the ground, so that building numbers stay as they are.
Run after build_buildings.py; safe to run again."""
import collections, gzip, json, numpy as np, shapely
from config import *
A = json.loads((WORK / "buildings.json").read_text()); by = {str(a["bin"]): i for i, a in enumerate(A)}; Z = dict(np.load(WORK / "buildings.npz")); V, I, vo, io = Z["V"], Z["I"], Z["vo"], Z["io"]; C = np.array([(a["x"], a["n"]) for a in A]); F, R = {}, collections.defaultdict(list)
for l in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8"):
    f = json.loads(l); p = f["properties"]; b = str(p.get("bin"))
    if b in by and p.get("height_roof") and f["geometry"] and b not in F: F[b] = f["geometry"]; R[(p.get("base_bbl"), round(float(p["height_roof"]), 2))].append(by[b])
rng = np.random.default_rng(1); out = []
for (lot, h), L in R.items():
    if len(L) < 2 or h * .3048 < 20 or not any(A[i]["src"] == 1 for i in L): continue
    for i in L:
        a = A[i]
        if a["src"] != 0 or a["y"] > 2014 or "twin" in a: continue
        g = shapely.transform(shapely.from_geojson(json.dumps(F[str(a["bin"])])), lambda q: np.column_stack(to_m.transform(q[:, 0], q[:, 1])) - (OX, OY)); q = rng.uniform(g.bounds[:2], g.bounds[2:], (900, 2)); q = q[shapely.contains_xy(g, q)][:80]; top, who = np.zeros(len(q)), np.full(len(q), -1)
        for j in np.flatnonzero(np.hypot(*(C - C[i]).T) < 200):
            v = V[vo[j]:vo[j + 1]].astype("f8")
            if A[j]["src"] != 1 or v[:, 0].max() < g.bounds[0] or v[:, 0].min() > g.bounds[2] or v[:, 1].max() < g.bounds[1] or v[:, 1].min() > g.bounds[3]: continue
            t = v[I[io[j]:io[j + 1]].reshape(-1, 3)]; f = shapely.polygons(t[:, :, :2]); m = shapely.area(f) > .05; f, t = f[m], t[m]
            for n, s in enumerate(q):
                k = shapely.contains_xy(f, *s)
                if k.any() and t[k][:, :, 2].max() > top[n]: top[n], who[n] = t[k][:, :, 2].max(), j
        if (who >= 0).mean() < .85: continue
        j = int(np.bincount(who[who >= 0]).argmax()); out.append(i); print(i, a["a"], "recorded", round(a["h"], 1), "m, surveyed roof", round(float(np.median(top[who >= 0])) - a["g"], 1), "m, part of", j); a.update(twin=j, h=.5, top=a["g"] + .5, base=a["g"], fl=1, r=0, e=0); A[j]["also"] = sorted({*A[j].get("also", []), a["bin"]}, key=str); V[vo[i]:vo[i + 1], 2] = a["g"] - 3
Z["V"] = V; print("second blocks taken out:", len(out), "| in all:", sum("twin" in a for a in A))
if out: np.savez(WORK / "buildings.npz", **Z); (WORK / "buildings.json").write_text(json.dumps(A)); P = np.load(WORK / "props.npy"); np.save(WORK / "props.npy", P[~np.isin(P[:, 0], out)])
