"""Shoreline and piers of the whole map area from OpenStreetMap (ODbL). New York's own river outline ends at the state line, and the lidar terrain is no use over open water.
Run: uv run --with osmium --with pyproj python pipeline/water_osm.py  -> data/raw/water_osm.json"""
import json, osmium
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); O = T.transform(-73.985656, 40.748433); F = "data/raw/nyc.osm.pbf"; out = []
for o in osmium.FileProcessor(F, osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(osmium.filter.TagFilter(("natural", "coastline"), ("man_made", "pier"))):
    p = [(n.lon, n.lat) for n in o.nodes if n.location.valid()] if o.is_way() else []
    if len(p) > 1: out.append(dict(id=o.id, kind="shore" if o.tags.get("natural") == "coastline" else "pier", floating=o.tags.get("floating") == "yes", closed=o.is_closed(), p=[[round(v - w, 2) for v, w in zip(T.transform(*c), O)] for c in p]))
json.dump(out, open("data/raw/water_osm.json", "w"), separators=(",", ":")); print("shore ways", sum(o["kind"] == "shore" for o in out), "piers", sum(o["kind"] == "pier" for o in out))
