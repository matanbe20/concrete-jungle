"""Broadway theatres round Times Square: name, place and outline from OpenStreetMap (ODbL) -> data/raw/theatres_osm.json. Run: uv run --with osmium --with pyproj python pipeline/theatres_osm.py"""
import json, osmium, pathlib
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); X0, Y0 = T.transform(-73.985656, 40.748433); xy = lambda lo, la: [round(v, 2) for v in ((lambda a, b: (a - X0, b - Y0))(*T.transform(lo, la)))]
R = []; KEEP = "name addr:housenumber addr:street theatre:genre theatre:type website capacity old_name alt_name operator".split()
fp = osmium.FileProcessor("data/raw/nyc.osm.pbf").with_areas().with_filter(osmium.filter.KeyFilter("amenity"))
for o in fp:
    if o.tags.get("amenity") != "theatre": continue
    if o.is_node(): p = [xy(o.lon, o.lat)]
    elif o.is_area(): p = [xy(n.lon, n.lat) for r in o.outer_rings() for n in r]
    else: continue
    cx, cy = (sum(q[i] for q in p) / len(p) for i in (0, 1))
    if -520 < cx < 420 and 560 < cy < 1950: R.append({"p": p, "c": [round(cx, 1), round(cy, 1)], **{k: o.tags[k] for k in KEEP if k in o.tags}})
R.sort(key=lambda r: r["c"][1]); pathlib.Path("data/raw/theatres_osm.json").write_text(json.dumps(R, ensure_ascii=False), encoding="utf8"); print(len(R))
for r in R: print(r.get("name"), r["c"], len(r["p"]), r.get("addr:housenumber", ""), r.get("addr:street", ""))
