"""Everything mapped along Manhattan's Hudson shore in OpenStreetMap (ODbL): piers, ships, parks, paths, trees, lamps, benches, railings, rocks. Strip: 330 m inland to 420 m out from the shoreline.
Run: uv run --with osmium --with pyproj python pipeline/hudson_osm.py  -> data/raw/hudson_osm.json"""
import json, collections, numpy as np, osmium
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); OX, OY = T.transform(-73.985656, 40.748433)
SH = np.array([(40.7005, -74.0165), (40.7055, -74.0185), (40.7180, -74.0163), (40.7290, -74.0118), (40.7430, -74.0095), (40.7570, -74.0045), (40.7720, -73.9945), (40.7990, -73.9750), (40.8250, -73.9590), (40.8500, -73.9465), (40.8720, -73.9310), (40.8790, -73.9260)])  # rough line of the shore, only to choose a strip
KEYS = "man_made leisure highway natural barrier historic tourism building landuse seamark:type waterway amenity attraction bridge railway artwork_type power boat ship".split(); out = []
def inside(lo, la): return 40.700 < la < 40.880 and -.0055 < lo - np.interp(la, SH[:, 0], SH[:, 1]) < .0035
def xy(l): x, y = T.transform(l.lon, l.lat); return [round(x - OX, 2), round(y - OY, 2)]
class H(osmium.SimpleHandler):
    def node(s, n):
        if len(n.tags) and any(k in n.tags for k in KEYS) and inside(n.location.lon, n.location.lat): out.append(dict(t="n", id=n.id, tags=dict(n.tags), p=[xy(n.location)]))
    def way(s, w):
        if not any(k in w.tags for k in KEYS): return
        L = [n.location for n in w.nodes if n.location.valid()]
        if len(L) > 1 and any(inside(l.lon, l.lat) for l in L[::max(1, len(L) // 12)]): out.append(dict(t="w", id=w.id, closed=w.is_closed(), tags=dict(w.tags), p=[xy(l) for l in L]))
if __name__ == "__main__":
    H().apply_file("data/raw/nyc.osm.pbf", locations=True); json.dump(out, open("data/raw/hudson_osm.json", "w"), separators=(",", ":")); C = collections.Counter(f"{o['t']} {k}={o['tags'][k]}" for o in out for k in KEYS if k in o["tags"]); print(len(out)); print(", ".join(f"{k} {v}" for k, v in C.most_common(130)))
