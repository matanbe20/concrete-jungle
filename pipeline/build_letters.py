"""Lettering on buildings as real outlines: traces each word from a large rendering, for src/lettering.js to extrude. Writes src/letters.json.
Coordinates: capital height 1, baseline 0, x centred."""
import json, numpy as np, shapely, mapbox_earcut as ec
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
F = "C:/Windows/Fonts/"; WORDS = [("TRUMP TOWER", "georgiab.ttf"), ("MACY'S", "seguisb.ttf"), ("THE", "segoeui.ttf"), ("WORLD'S", "segoeui.ttf"), ("LARGEST", "segoeui.ttf"), ("STORE", "segoeui.ttf")] + [(c, "seguisb.ttf") for c in "MACYS"] + [(t, "georgia.ttf") for t in ("GRAND CENTRAL", "TERMINAL", "GRAND CENTRAL TERMINAL", "PERSHING SQUARE")] + [("TKTS", "seguisb.ttf"), ("O N E   W O R L D   T R A D E   C E N T E R", "segoeui.ttf")]
def trace(t, font):
    f = ImageFont.truetype(F + font, 300); x0, y0, x1, y1 = f.getbbox(t); im = Image.new("L", (x1 - x0 + 20, y1 - y0 + 20)); ImageDraw.Draw(im).text((10 - x0, 10 - y0), t, 255, f); a = np.asarray(im) > 127; R = []
    for y, row in enumerate(a): d = np.flatnonzero(np.diff(np.concatenate([[0], row.astype(int), [0]]))); R += [shapely.box(p, y, q, y + 1) for p, q in zip(d[::2], d[1::2])]
    g = shapely.union_all(R).buffer(.6).buffer(-.6).simplify(.9); cb = f.getbbox("H"); cap = cb[3] - cb[1]; base = 10 + f.getbbox("H")[3] - y0; w = a.shape[1]; V, I, C = [], [], []
    for p in shapely.get_parts(g):
        if p.area < 60: continue
        rings = [np.array(r.coords)[:-1] for r in [p.exterior, *p.interiors]]; q = np.concatenate(rings); ends = np.cumsum([len(r) for r in rings]).astype("u4"); I += (ec.triangulate_float64(q, ends) + len(V)).tolist(); s = 0
        for e in ends.tolist(): C.append([len(V) + s, len(V) + e]); s = e
        V += q.tolist()
    V = np.array(V); V = np.column_stack([(V[:, 0] - w / 2) / cap, (base - V[:, 1]) / cap]); return {"w": round((w - 20) / cap, 3), "v": V.round(3).ravel().tolist(), "i": I, "c": C}
out = {t: trace(t, f) for t, f in WORDS}; Path("src/letters.json").write_text(json.dumps(out, separators=(",", ":"))); print({k: (v["w"], len(v["i"]) // 3) for k, v in out.items()}, Path("src/letters.json").stat().st_size)
