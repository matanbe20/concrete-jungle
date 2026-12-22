"""Mean surrounding building height -> skylight occlusion map (8 m px, 8 bit), so street canyons get the right amount of sky."""
import json, numpy as np, rasterio.features, rasterio.transform, gzip, shapely
from PIL import Image
from scipy.ndimage import gaussian_filter
from config import *
A = json.loads((WORK / "buildings.json").read_text()); x = np.array([a["x"] for a in A]); n = np.array([a["n"] for a in A]); R = 8; x0, y1 = np.floor(x.min() / 512) * 512 - 512, np.ceil(n.max() / 512) * 512 + 512; W = int((np.ceil(x.max() / 512) * 512 + 512 - x0) / R); H = int((y1 - np.floor(n.min() / 512) * 512 + 512) / R)
by = {a["id"]: a for a in A}; S = []
for l in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8"):
    f = json.loads(l); a = by.get(int(f["properties"]["doitt_id"]))
    if a and f["geometry"]: S.append((shapely.transform(shapely.geometry.shape(f["geometry"]), lambda c: np.column_stack(to_m.transform(c[:, 0], c[:, 1])) - (OX, OY)), min(a["h"], 160)))
S.sort(key=lambda s: s[1]); g = rasterio.features.rasterize(S, (H, W), transform=rasterio.transform.from_origin(x0, y1, R, R), all_touched=True, dtype="float32")
m = .55 * gaussian_filter(g, 4) + .45 * gaussian_filter(g, 11)
Image.fromarray(np.clip(m * 2, 0, 255).astype("u1")).save(OUT / "svf.png"); (OUT / "svf.json").write_text(json.dumps(dict(x0=float(x0), z0=float(-y1), w=W * R, h=H * R))); print(W, H, m.max())
