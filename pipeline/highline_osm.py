"""Paths, stairs and lifts of the High Line from OpenStreetMap (data/raw/nyc.osm.pbf) -> data/raw/highline_osm.json. Run: uv run --with osmium --with pyproj python pipeline/highline_osm.py"""
import json, osmium
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); OX, OY = T.transform(-73.985656, 40.748433); BOX = (-74.0105, 40.7385, -73.9985, 40.7575); out = []
class H(osmium.SimpleHandler):
    def way(self, w):
        t = dict(w.tags)
        if t.get("highway") not in ("footway", "path", "steps", "pedestrian", "elevator") and t.get("man_made") != "bridge": return
        try: p = [(n.lon, n.lat) for n in w.nodes]
        except osmium.InvalidLocationError: return
        if not (BOX[0] < p[0][0] < BOX[2] and BOX[1] < p[0][1] < BOX[3]) or not (t.get("name") == "High Line" or t.get("layer", "0") not in ("0", "-1", "-2") or t.get("bridge")): return
        out.append(dict(id=w.id, t={k: t[k] for k in ("highway", "man_made", "name", "layer", "bridge", "covered", "surface", "step_count") if k in t}, p=[[round(x - OX, 2), round(y - OY, 2)] for x, y in (T.transform(*q) for q in p)]))
H().apply_file("data/raw/nyc.osm.pbf", locations=True, idx="flex_mem"); json.dump(out, open("data/raw/highline_osm.json", "w")); print(len(out), "ways")
