"""8 m map of the city that glass facades mirror. Red: roof height above datum, (h/510)^0.5. Green: wall brightness. Blue: wall warmth (0 blue glass .. 1 red brick).
Heights are real; tones follow each building's facade style. -> tiles/mirror.png, same frame as svf.json"""
import gzip, json, numpy as np, rasterio.features, rasterio.transform, shapely
from PIL import Image
from build_tiles import Z as demz
from config import *
A = json.loads((WORK / "buildings.json").read_text()); j = json.loads((OUT / "svf.json").read_text()); R = 8; W, H = j["w"] // R, j["h"] // R; tr = rasterio.transform.from_origin(j["x0"], -j["z0"], R, R); by = {a["id"]: i for i, a in enumerate(A)}
TONE = [(.32, .85), (.34, .95), (.60, .62), (.72, .52), (.22, .25), (.60, .58), (.62, .60), (.34, .30), (.70, .55), (.46, .80), (.80, .50), (.62, .55), (.72, .50)]; rng = np.random.default_rng(5); jit = rng.uniform(.8, 1.2, len(A)); G = []
for l in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8"):
    f = json.loads(l); i = by.get(int(f["properties"]["doitt_id"]))
    if i is not None and f["geometry"]: G.append((shapely.transform(shapely.geometry.shape(f["geometry"]), lambda c: np.column_stack(to_m.transform(c[:, 0], c[:, 1])) - (OX, OY)), i))
G.sort(key=lambda s: A[s[1]]["g"] + A[s[1]]["h"]); ix = rasterio.features.rasterize([(g, i + 1) for g, i in G], (H, W), transform=tr, dtype="int32")
x, y = np.meshgrid(j["x0"] + (np.arange(W) + .5) * R, -j["z0"] - (np.arange(H) + .5) * R); h = np.nan_to_num(demz(x.ravel(), y.ravel()).reshape(H, W)).clip(0, 90)
roof = np.array([0] + [a["g"] + a["h"] for a in A]); st = np.array([4] + [a["st"] for a in A]); T = np.array(TONE); m = ix > 0; h = np.where(m, roof[ix], h); L = np.where(m, T[st[ix], 0] * np.concatenate([[1], jit])[ix], .45); C = np.where(m, T[st[ix], 1], .55)
Image.fromarray(np.stack([np.sqrt(h.clip(0, 510) / 510), L.clip(0, 1), C], -1).__mul__(255).round().astype("u1")).save(OUT / "mirror.png", optimize=True); print(W, H, "built share", round(float(m.mean()), 3), "max", h.max(), (OUT / "mirror.png").stat().st_size // 1024, "kB")
