"""data/work -> flat little-endian buffers per tile for pack.mjs, plus the global building table and search index."""
import json, struct, sys, numpy as np
from build_tiles import Z as demz
from config import *
TS = 512; ZZ = np.load(WORK / "buildings.npz"); V, N, D, I, vo, io = (ZZ[k] for k in ("V", "N", "D", "I", "vo", "io")); A = json.loads((WORK / "buildings.json").read_text())
P = np.load(WORK / "props.npy"); (WORK / "raw").mkdir(exist_ok=True); tiles = json.loads((WORK / "tiles.json").read_text()); man = []
def q(a, s): return np.clip(np.round(a * s), -32767, 32767).astype("<i2")
for i, j in tiles:
    t = np.load(WORK / "tiles" / f"{i}_{j}.npz"); cx, cy = (i + .5) * TS, (j + .5) * TS; bs = t["b"]; out = {}; h = {}
    def put(k, a, stride=None): out[k] = np.ascontiguousarray(a)
    if len(bs):
        vi = np.concatenate([np.arange(vo[b], vo[b + 1]) for b in bs]); ii = []; base = 0
        for b in bs: ii.append(I[io[b]:io[b + 1]].astype("i8") + base); base += vo[b + 1] - vo[b]
        v = V[vi]; bid = np.repeat(bs, [vo[b + 1] - vo[b] for b in bs])
        pos = np.column_stack([q(v[:, 0] - cx, 64), q(v[:, 2] - 256, 64), q(-(v[:, 1] - cy), 64), (bid - 32767).astype("<i2")])
        n = N[vi]; nr = np.clip(np.round(np.column_stack([n[:, 0], n[:, 2], -n[:, 1], np.zeros(len(n))]) * 127), -127, 127).astype("i1")
        d = D[vi]; roof = d[:, 1] < 0
        uv = np.column_stack([np.clip(d[:, 0] * 64, 0, 65535), np.where(roof, 0, np.clip(d[:, 1] * 64, 1, 65535)), np.clip((d[:, 2] + 32) * 64, 0, 65535), np.clip((d[:, 3] + 32) * 64, 0, 65535)]).round().astype("<u2")
        put("bpos", pos); put("bnor", nr); put("buv", uv); put("bidx", np.concatenate(ii).astype("<u4")); h["top"] = float(v[:, 2].max())
    g, c, gi = t["gV"], t["gC"], t["gI"]
    if len(g):
        put("gpos", np.column_stack([q(g[:, 0] - cx, 64), q(g[:, 2], 128), q(-(g[:, 1] - cy), 64), c.astype("<i2")])); put("gidx", gi.astype("<u4")); h["lo"], h["hi"] = float(g[:, 2].min()), float(g[:, 2].max())
    k = np.isin(P[:, 0], bs); pr = P[k]
    put("props", np.column_stack([pr[:, 1], pr[:, 2] - cx, pr[:, 4], -(pr[:, 3] - cy), pr[:, 5], pr[:, 6]]).astype("<f4"))
    def inst(a): return np.column_stack([a[:, 0] - cx, a[:, 2], -(a[:, 1] - cy), *(a[:, 3:].T)]).astype("<f4") if len(a) else np.zeros((0, 4), "<f4")
    put("trees", inst(t["trees"])); put("lamps", inst(t["lamps"])); put("sig", inst(t["sig"]))
    gx, gy = np.meshgrid(np.arange(65) * 8 + i * TS, (j + 1) * TS - np.arange(65) * 8); put("dem", demz(gx.ravel(), gy.ravel()).astype("<f4").reshape(-1, 1))
    graph = json.loads((WORK / "tiles" / f"{i}_{j}.json").read_text())
    meta = dict(i=i, j=j, c=[cx, -cy], **h, a={k: [str(a.dtype), a.shape[1] if a.ndim > 1 else 1, len(a)] for k, a in out.items()}, graph=graph)
    b = json.dumps(meta, separators=(",", ":")).encode(); b += b" " * (-len(b) % 4)
    with open(WORK / "raw" / f"{i}_{j}.raw", "wb") as f:
        f.write(struct.pack("<I", len(b))); f.write(b)
        for a in out.values(): r = a.tobytes(); f.write(r + b"\0" * (-len(r) % 4))
OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(7)
import shapely
_l = lambda P: shapely.LineString([(x - OX, y - OY) for x, y in (to_m.transform(*q) for q in P)])
bow = shapely.union(_l([(-73.98665, 40.75560), (-73.98455, 40.76095)]), _l([(-73.98735, 40.75605), (-73.98305, 40.76190)])).buffer(62)
ts = {i for i, a in enumerate(A) if a["h"] > 9 and bow.distance(shapely.Point(a["x"], a["n"])) < .45 * a["area"] ** .5}; print("Times Square frontage buildings", len(ts))
T = np.array([[a["g"], a["top"], a["fl"], a["st"], a["y"], rng.random(), a["r"], 5 if a["bin"] == 1022621 or (i in ts and a["area"] < 900 and a["h"] > 90) else 4 if i in ts else {"1": 1, "2": 1, "3": 1, "4": 2, "5": 3}.get(a["u"], 0), a["base"], a["src"], a["h"], a["ang"]] for i, a in enumerate(A)], "<f4"); T.tofile(OUT / "buildings.bin")
idx = [[a["bin"], a["a"], round(a["h"], 1), a["y"], int(a["fl"]), a["x"], -a["n"], a["e"], a["cls"], a["g"]] for a in A]
(OUT / "search.json").write_text(json.dumps(idx, separators=(",", ":"))); print("tiles", len(tiles), "buildings", len(A))
