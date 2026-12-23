"""Rockefeller Center and Radio City from OpenStreetMap (ODbL): everything mapped between Fifth and Sixth Avenue, 47th and 52nd Street.
Run: uv run --with osmium --with pyproj python pipeline/rock_osm.py  -> data/raw/rock_osm.json"""
import json, osmium
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); O = T.transform(-73.985656, 40.748433); xy = lambda a, b: [round(v - w, 2) for v, w in zip(T.transform(a, b), O)]; W, S, E, N = -73.9822, 40.7566, -73.9762, 40.7612
if __name__ == "__main__":
    out = []; into = lambda l: l.valid() and W < l.lon < E and S < l.lat < N
    for o in osmium.FileProcessor("data/raw/nyc.osm.pbf", osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(osmium.filter.EmptyTagFilter()):
        t = {k: v for k, v in o.tags if not k.startswith(("addr", "tiger", "nycdoitt"))}
        if o.is_node():
            if into(o.location): out.append(dict(id=o.id, k="n", t=t, p=xy(o.location.lon, o.location.lat)))
        elif o.is_way() and len(o.nodes) and into(o.nodes[0].location): out.append(dict(id=o.id, k="w", t=t, p=[xy(n.location.lon, n.location.lat) for n in o.nodes if n.location.valid()]))
    json.dump(out, open("data/raw/rock_osm.json", "w"), separators=(",", ":")); print("features", len(out))
