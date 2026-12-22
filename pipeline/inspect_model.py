"""Measure how well the 2014 3D model joins to today's footprints (Manhattan)."""
import glob, gzip, json, collections, numpy as np, pyogrio, shapely
from config import RAW
fp = {}
with gzip.open(RAW/"footprints.ndjson.gz","rt",encoding="utf8") as f:
    for l in f:
        p = json.loads(l)["properties"]
        if (p.get("bin") or "").startswith("1"): fp[int(p["doitt_id"])] = p
print("current Manhattan footprints", len(fp), collections.Counter(p.get("feature_code") for p in fp.values()).most_common(8))
seen, tri, hd, parts0 = {}, 0, [], None
for g in glob.glob(str(RAW/"mp/**/DA1[23]_*.gdb"), recursive=True):
    meta, _, geom, flds = pyogrio.raw.read(g, layer="Buildings_3D_Multipatch")
    geoms = shapely.from_wkb(geom); bin_, did = flds[0], flds[1]
    for G, b, d in zip(geoms, bin_, did):
        if not str(b).startswith("1"): continue
        c = shapely.get_coordinates(G, include_z=True); seen[int(d)] = (c[:,2].min(), c[:,2].max(), len(shapely.get_parts(G)), len(c))
        if parts0 is None and len(c) > 60: parts0 = (b, [shapely.get_coordinates(p, include_z=True).round(1).tolist() for p in shapely.get_parts(G)[:4]])
print("model Manhattan", len(seen)); print("sample", parts0)
m = set(seen) & set(fp); print("matched", len(m), "| only current", len(set(fp)-m), "| only 2014", len(set(seen)-m))
d = np.array([(seen[i][1]-float(fp[i].get("ground_elevation") or 0)) - float(fp[i].get("height_roof") or 0) for i in m])
print("height diff ft pct 1/5/25/50/75/95/99", np.percentile(d,[1,5,25,50,75,95,99]).round(1), "within 10ft", (abs(d)<10).mean().round(4))
print("verts", sum(s[3] for s in seen.values()), "polys", sum(s[2] for s in seen.values()))
new = sorted((float(fp[i].get("height_roof") or 0), fp[i].get("bin"), fp[i].get("construction_year")) for i in set(fp)-m)[::-1]
print("tallest unmatched", new[:14]); print("missing height", sum(not p.get("height_roof") for p in fp.values()))
