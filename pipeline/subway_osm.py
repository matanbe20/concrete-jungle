"""Subway entrances: the MTA's list (type, station, lines; data.ny.gov i9wp-a4ja) and OpenStreetMap's entrances, stairs and passages (ODbL).
Run: uv run --with osmium --with pyproj python pipeline/subway_osm.py  -> data/raw/mta_entrances.json, data/raw/subway_osm.json"""
import json, urllib.request, osmium
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); O = T.transform(-73.985656, 40.748433); xy = lambda a, b: [round(v - w, 2) for v, w in zip(T.transform(a, b), O)]; F = "data/raw/nyc.osm.pbf"
if __name__ == "__main__":
    q = urllib.request.Request("https://data.ny.gov/resource/i9wp-a4ja.json?$limit=5000&borough=M", headers={"User-Agent": "manhattan3d-pipeline"}); M = json.load(urllib.request.urlopen(q, timeout=60)); json.dump(M, open("data/raw/mta_entrances.json", "w"))
    ent = {o.id: dict(id=o.id, p=xy(o.lon, o.lat), t=dict(o.tags)) for o in osmium.FileProcessor(F, osmium.osm.NODE).with_filter(osmium.filter.TagFilter(("railway", "subway_entrance"))) if o.is_node()}; ways = []
    for o in osmium.FileProcessor(F, osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(osmium.filter.KeyFilter("highway")):
        if not o.is_way() or o.tags.get("highway") not in ("steps", "footway", "corridor", "pedestrian", "path"): continue
        n = [k.ref for k in o.nodes]
        if not any(k in ent for k in n): continue
        p = [xy(k.lon, k.lat) for k in o.nodes if k.location.valid()]
        if len(p) == len(n): ways.append(dict(id=o.id, n=n, p=p, t={k: v for k, v in o.tags if k in ("highway", "layer", "level", "tunnel", "incline", "width", "step_count", "conveying", "indoor", "covered")}))
    json.dump(dict(ent=list(ent.values()), ways=ways), open("data/raw/subway_osm.json", "w"), separators=(",", ":")); print("MTA entrances", len(M), "mapped entrances", len(ent), "ways at them", len(ways))
