"""data/work -> flat little-endian buffers per tile for pack.mjs, plus the global building table and search index."""
import json, struct, sys, numpy as np
from build_tiles import Z as demz
from config import *
TS = 512; ZZ = np.load(WORK / "buildings.npz"); V, N, D, I, vo, io = (ZZ[k] for k in ("V", "N", "D", "I", "vo", "io")); A = json.loads((WORK / "buildings.json").read_text())
import washington, duffy, terminal, hudson, yards, bethesda, belvedere, guggenheim, highline  # the survey has the Washington Arch as one solid block and the red steps as a box: give them an opening and a climb; Grand Central gets the shops under its terrace, as blocks that only stop people (src/facade.js does not draw them)
def swap(b, v, i, keep=False):  # keep: add to the surveyed building instead of replacing it
    global V, N, D, I, vo, io
    n, d, i = np.zeros((len(v), 3)), np.zeros((len(v), D.shape[1])), np.asarray(i).ravel()
    if keep: r = slice(vo[b], vo[b + 1]); i = np.r_[I[io[b]:io[b + 1]], i + vo[b + 1] - vo[b]]; v, n, d = np.vstack([V[r], v]), np.vstack([N[r], n]), np.vstack([D[r], d])
    s = lambda M, o, new: np.concatenate([M[:o[b]], new.astype(M.dtype), M[o[b + 1]:]]); V, N, D, I = s(V, vo, v), s(N, vo, n), s(D, vo, d), s(I, io, i)
    vo, io = (np.concatenate([o[:b + 1], o[b + 1:] + n - (o[b + 1] - o[b])]) for o, n in ((vo.astype("i8"), len(v)), (io.astype("i8"), len(i))))
for b in range(len(vo) - 1):  # three surveyed towers (One World Trade Center among them) are stored inside out: walkers would pass through their walls
    q = I[io[b]:io[b + 1]].reshape(-1, 3)
    if len(q):
        v = V[vo[b]:vo[b + 1]].astype("f8"); v = (v - v.mean(0))[q]
        if np.einsum("ij,ij->", v[:, 0], np.cross(v[:, 1], v[:, 2])) < 0: I[io[b]:io[b + 1]] = q[:, ::-1].ravel(); N[vo[b]:vo[b + 1]] *= -1; print("turned right side out:", b, A[b]["a"])
_i = I[io[40838]:io[40839]].reshape(-1, 3); _c = V[vo[40838]:vo[40839]].astype("f8")[_i].mean(1) - (-2324.62, -3933.70, 0)  # One World Trade Center: low site buildings the survey joins to its south-east side are gone today
_k = ~((_c[:, 2] < 12) & ((_c[:, :2] @ [.8698, -.4934] > 33.5) | (_c[:, :2] @ [-.4934, -.8698] > 34))); print("One World Trade Center: annex triangles left out", (~_k).sum()); swap(40838, V[vo[40838]:vo[40839]], _i[_k])
_r = slice(vo[30696], vo[30697]); _v = V[_r].astype("f8"); _s = _v[:, 0] * .8573 - _v[:, 1] * .5148; _c = _v[:, 0] * .5148 + _v[:, 1] * .8573 + 4652.85 + 2.35 - .0225 * (_s + 161)  # the Winter Garden: the survey's glass vaults are full of holes. They stay, to stop walkers, but tucked in below the vaults of src/winter.js
for s0, s1, w in ((-166, -149.5, 15.4), (-149.5, -135, 18), (-135, -121.5, 15.6), (-121.5, -108, 12.8), (-108, -96.8, 11)): _m = (_s >= s0 - .3) & (_s < s1 + .3) & (abs(_c) < w + 1.2) & (_v[:, 2] > 24.2); _v[_m, 2] = 24.2
_m = (_s > -166) & (_s < -160.4) & (abs(_c) < 16.6); _v[_m, 0] += (-160.4 - _s[_m]) * .8573; _v[_m, 1] -= (-160.4 - _s[_m]) * .5148; V[_r] = _v; print("Winter Garden: front points moved in", int(_m.sum()))
swap(washington.ARCH, *washington.arch()); swap(duffy.BOOTH, *duffy.solid()); swap(terminal.GCT, *terminal.podium(), True); swap(yards.VESSEL, *duffy.block(yards.feet())); swap(yards.LIFT, *duffy.block(yards.feet()[:1])); _b = lambda a0, a1, b0, b1, y0, y1: ([tuple(bethesda.at(a, b)) for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))], y0, y1); swap(belvedere.CASTLE, *belvedere.solid()); swap(guggenheim.MUSEUM, *guggenheim.solid()); swap(bethesda.TERRACE, *duffy.block([_b(-2.4, 2.4, -2.4, 2.4, 17, 23)])); swap(bethesda.MALL, *duffy.block([_b(5.5, 5.9, -103.3, -80, 17, 24.4)]))
for _b, _g, _z0, _z1 in highline.openings():  # the High Line runs through these
    _r, _q = slice(vo[_b], vo[_b + 1]), slice(io[_b], io[_b + 1]); _v, _n, _d, _i = highline.carve(V[_r], N[_r], D[_r], I[_q], _g, _z0, _z1); print("High Line opening:", _b, A[_b]["a"], len(I[_q]) // 3, "->", len(_i) // 3, "triangles"); swap(_b, _v, _i); _r = slice(vo[_b], vo[_b + 1]); N[_r] = _n; D[_r] = _d
for _b, _z in highline.LOW.items(): _r = slice(vo[_b], vo[_b + 1]); V[_r, 2] = np.minimum(V[_r, 2], _z)
P = np.load(WORK / "props.npy"); (WORK / "raw").mkdir(exist_ok=True); tiles = json.loads((WORK / "tiles.json").read_text()); man = []
DT = np.load(WORK / "details.npy").astype("f8"); _k = np.floor(DT[:, 1:3] / TS).astype(int); _o = np.lexsort((_k[:, 1], _k[:, 0])); DT = DT[_o]; _k = _k[_o]; _c = np.nonzero(np.concatenate([[True], (_k[1:] != _k[:-1]).any(1), [True]]))[0]; DS = {tuple(_k[a].tolist()): slice(a, b) for a, b in zip(_c[:-1], _c[1:])}
WALK = json.loads((WORK / "walks.json").read_text())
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
    dk = DT[DS[i, j]] if (i, j) in DS else DT[:0]; put("det", np.column_stack([dk[:, 0], np.round((dk[:, 1] - cx) * 100), np.round(dk[:, 3] * 50), np.round(-(dk[:, 2] - cy) * 100), np.round(np.mod(dk[:, 4] + np.pi, 2 * np.pi) * 1000 - np.pi * 1000), np.round(dk[:, 5:8] * 200), np.round(dk[:, 8] * 32000)]).clip(-32767, 32767).astype("<i2") if len(dk) else np.zeros((0, 9), "<i2")); put("trees", inst(t["trees"])); put("lamps", inst(t["lamps"])); put("sig", inst(t["sig"]))
    gx, gy = np.meshgrid(np.arange(65) * 8 + i * TS, (j + 1) * TS - np.arange(65) * 8); put("dem", hudson.grid(gx.ravel(), gy.ravel(), demz(gx.ravel(), gy.ravel())).astype("<f4").reshape(-1, 1))
    graph = json.loads((WORK / "tiles" / f"{i}_{j}.json").read_text()); W = WALK[f"{i}_{j}"]; graph = [{**s, "wk": W["wk"].get(str(n), [])} for n, s in enumerate(graph)] + W["sq"]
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
print("tiles", len(tiles), "buildings", len(A))

import build_looks  # noqa: E402,F401  the table was just rewritten: put the landmark finishes back
