"""Street-lamp illuminance on a 4 m grid (all lamps in the built tiles) -> tiles/lamp.png, aligned with svf.json"""
import json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from config import *
Image.MAX_IMAGE_PIXELS = None; j = json.loads((OUT / "svf.json").read_text()); R = 4; W, H = int(j["w"] / R), int(j["h"] / R); g = np.zeros((H, W), "f4"); n = 0
for a, b in json.loads((WORK / "tiles.json").read_text()):
    t = np.load(WORK / "tiles" / f"{a}_{b}.npz")["lamps"]
    if not len(t): continue
    ang = t[:, 3]; x, y = t[:, 0] + np.cos(ang) * 2.6, t[:, 1] + np.sin(ang) * 2.6; c, r = ((x - j["x0"]) / R - .5), ((-y - j["z0"]) / R - .5); n += len(t); ci, ri = np.floor(c).astype(int), np.floor(r).astype(int); fc, fr = c - ci, r - ri
    for dc, dr, w in ((0, 0, (1 - fc) * (1 - fr)), (1, 0, fc * (1 - fr)), (0, 1, (1 - fc) * fr), (1, 1, fc * fr)): np.add.at(g, (np.clip(ri + dr, 0, H - 1), np.clip(ci + dc, 0, W - 1)), w)
import wtc; q = np.array(wtc.W["lamps"]); np.add.at(g, (((-q[:, 1] - j["z0"]) / R).astype(int), ((q[:, 0] - j["x0"]) / R).astype(int)), .45)  # light posts of the World Trade Center plaza
m = gaussian_filter(g, 1.25) * 7.5 + gaussian_filter(g, 3.6) * 22; Image.fromarray((np.clip(m / 2, 0, 1) ** .5 * 255).astype("u1")).save(OUT / "lamp.png", optimize=True); print(W, H, "lamps", n, "p50/99 lit", np.percentile(m[m > .02], [50, 99]))
