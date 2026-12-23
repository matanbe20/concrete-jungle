"""Night layer. Street lamps as light points (Manhattan: the lamps in the built tiles; Brooklyn, Queens, Bronx: every 38 m along the real
street centerlines, alternating sides), the street-light map, and a 16 m skyline map the water uses for reflections.
-> tiles/lamps.bin (int16 x, y, z in half metres), tiles/lamp.png, tiles/skyline.png. Lamp spacing is an approximation, streets are real."""
import gzip, json, numpy as np, shapely
from PIL import Image
from scipy.ndimage import gaussian_filter
from config import *
from build_tiles import Z, load
j = json.loads((OUT / "svf.json").read_text()); X0, Z0, WW, HH = j["x0"], j["z0"], j["w"], j["h"]; L = []
for a, b in json.loads((WORK / "tiles.json").read_text()):
    t = np.load(WORK / "tiles" / f"{a}_{b}.npz")["lamps"]
    if len(t): L.append(np.column_stack([t[:, 0] + np.cos(t[:, 3]) * 2.2, t[:, 1] + np.sin(t[:, 3]) * 2.2, t[:, 2] + 9.0]))
M = np.concatenate(L); g, P = load("centerline"); Q = []
for s, p in zip(g, P):
    if str(p.get("boroughcode")) == "1" or str(p.get("rw_type")) not in ("1", "2", "3", "4", "9"): continue
    w = float(p.get("streetwidth") or p.get("street_width") or 30) * FT / 2
    for k, d in enumerate(np.arange(12, s.length, 38)):
        a, b = s.interpolate(d), s.interpolate(min(d + 1, s.length)); n = np.array([a.y - b.y, b.x - a.x]); n /= max(np.hypot(*n), 1e-6); Q.append((a.x + n[0] * w * (-1) ** k, a.y + n[1] * w * (-1) ** k))
Q = np.array(Q); ok = (Q[:, 0] > X0) & (Q[:, 0] < X0 + WW) & (-Q[:, 1] > Z0) & (-Q[:, 1] < Z0 + HH); Q = Q[ok]; zq = np.array(Z(Q[:, 0], Q[:, 1])); Q = np.column_stack([Q, np.nan_to_num(zq) + 9]); A = np.concatenate([M, Q])
np.round(np.column_stack([A[:, 0], A[:, 2], -A[:, 1]]) * 2).astype("<i2").tofile(OUT / "lamps.bin"); print("lamps Manhattan", len(M), "other boroughs", len(Q))
R = 4; W, H = int(WW / R), int(HH / R); G = np.zeros((H, W), "f4"); c, r = (A[:, 0] - X0) / R - .5, (-A[:, 1] - Z0) / R - .5; ci, ri = np.floor(c).astype(int), np.floor(r).astype(int); fc, fr = c - ci, r - ri
for dc, dr, w in ((0, 0, (1 - fc) * (1 - fr)), (1, 0, fc * (1 - fr)), (0, 1, (1 - fc) * fr), (1, 1, fc * fr)): np.add.at(G, (np.clip(ri + dr, 0, H - 1), np.clip(ci + dc, 0, W - 1)), w)
import wtc; q = np.array(wtc.W["lamps"]); d = np.load(WORK / "details.npy"); d = d[(d[:, 0] == 22) | (d[:, 0] == 23) | (d[:, 0] == 7)]  # lamps in the parks (plamp), light posts of the World Trade Center plaza; lanterns of the Hudson esplanades (lampb, lamph in build_details.py)
for x, y, w in ((q[:, 0], q[:, 1], .45), (d[:, 1], d[:, 2], .4)): np.add.at(G, (((-y - Z0) / R).astype(int).clip(0, H - 1), ((x - X0) / R).astype(int).clip(0, W - 1)), w)
m = gaussian_filter(G, 1.25) * 7.5 + gaussian_filter(G, 3.6) * 22; Image.fromarray((np.clip(m / 2, 0, 1) ** .5 * 255).astype("u1")).save(OUT / "lamp.png", optimize=True)
B = json.loads((WORK / "buildings.json").read_text()); S = np.zeros((HH // 16, WW // 16), "f4")
def mark(x, n, h, a): 
    k = max(0, int(np.sqrt(a) / 32)); i, q = int((x - X0) // 16), int((-n - Z0) // 16)
    if 0 <= q < S.shape[0] and 0 <= i < S.shape[1]: v = S[max(0, q - k):q + k + 1, max(0, i - k):i + k + 1]; np.maximum(v, h, out=v)
for b in B: mark(b["x"], b["n"], b["h"], b["area"])
for l in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8"):
    f = json.loads(l); p = f["properties"]
    if f["geometry"] and str(p["bin"])[0] != "1":
        e = np.array(f["geometry"]["coordinates"][0][0] if f["geometry"]["type"] == "MultiPolygon" else f["geometry"]["coordinates"][0]); x, y = to_m.transform(*e.mean(0)[:2]); mark(x - OX, y - OY, float(p.get("height_roof") or 0) * FT, 200)
Image.fromarray((np.clip(S / 510, 0, 1) ** .5 * 255).astype("u1")).save(OUT / "skyline.png", optimize=True); print("skyline", S.shape, "max", S.max(), {f: (OUT / f).stat().st_size // 1024 for f in ("lamps.bin", "lamp.png", "skyline.png")})
