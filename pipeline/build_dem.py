"""Clean terrain for the detailed area: extend land heights under water edges, light smoothing. -> data/work/dem.npy + dem.json"""
import json, numpy as np, rasterio
from scipy import ndimage as nd
from config import *
x0, y0 = to_m.transform(MANHATTAN[0], MANHATTAN[1]); x1, y1 = to_m.transform(MANHATTAN[2], MANHATTAN[3])
with rasterio.open(RAW / "dem_2m.tif") as r:
    w = rasterio.windows.from_bounds(x0 - 600, y0 - 600, x1 + 600, y1 + 600, r.transform).round_offsets().round_lengths()
    a = r.read(1, window=w, boundless=True, fill_value=np.nan); b = rasterio.windows.bounds(w, r.transform)
wet = ~(a > -0.4)
i = nd.distance_transform_edt(wet, return_distances=False, return_indices=True)
a = a[i[0], i[1]]; a = nd.gaussian_filter(a, 1.2).astype("f4")
np.save(WORK / "dem.npy", a)
(WORK / "dem.json").write_text(json.dumps(dict(x0=b[0] - OX + 1, y1=b[3] - OY - 1, res=2.0, shape=a.shape)))
print(a.shape, a.min(), a.max())
