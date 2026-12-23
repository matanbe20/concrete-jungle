"""World Trade Center site from OpenStreetMap (ODbL): outlines of the two memorial pools and the Oculus, and every mapped tree in the surrounding blocks.
Run: uv run --with osmium --with pyproj python pipeline/wtc_osm.py  -> src/wtc.json, data/raw/wtc_trees.json, data/raw/wtc_lamps.json. Then `python pipeline/wtc.py` adds the plaza's lamps with their ground height to src/wtc.json"""
import json, osmium
from pyproj import Transformer
T = Transformer.from_crs(4326, 32118, always_xy=True); OX, OY = T.transform(-73.985656, 40.748433); BOX = (-74.0165, 40.7095, -74.0085, 40.7145)
WAYS = {795916383: "inner0", 795916382: "void0", 278033606: "oculus"}
def xy(n): x, y = T.transform(n.lon, n.lat); return [round(x - OX, 2), round(y - OY, 2)]
ways, trees, lamps = {}, [], []
class H(osmium.SimpleHandler):
    def node(s, n):
        if n.tags.get("highway") == "street_lamp" and BOX[0] < n.location.lon < BOX[2] and BOX[1] < n.location.lat < BOX[3]: lamps.append(xy(n.location))
        if n.tags.get("natural") == "tree" and BOX[0] < n.location.lon < BOX[2] and BOX[1] < n.location.lat < BOX[3]: trees.append(xy(n.location))
    def way(s, w):
        try: a = w.nodes[0].location
        except Exception: return
        if a.valid() and BOX[0] < a.lon < BOX[2] and BOX[1] < a.lat < BOX[3] and len(w.tags) and w.is_closed(): ways[w.id] = [xy(n.location) for n in w.nodes][:-1]
H().apply_file("data/raw/nyc.osm.pbf", locations=True)
def near(c, lo, hi):  # closed square ways round a pool's middle, by side length
    L = []
    for i, p in ways.items():
        if len(p) != 4: continue
        m = [sum(q[k] for q in p) / 4 for k in (0, 1)]; s = sum(((p[k][0] - p[k - 1][0]) ** 2 + (p[k][1] - p[k - 1][1]) ** 2) ** .5 for k in range(4)) / 4
        if abs(m[0] - c[0]) < 4 and abs(m[1] - c[1]) < 4 and lo < s < hi: L.append((s, i))
    s, i = max(L); print("way", i, "side", round(s, 1)); return ways[i]
C = ((-2324.7, -4030.4), (-2316.7, -4153.7)); out = dict(pools=[dict(outer=near(c, 52, 56), inner=near(c, 48, 52), void=near(c, 10, 16)) for c in C], oculus=ways[278033606])
json.dump(out, open("src/wtc.json", "w"), separators=(",", ":")); json.dump(trees, open("data/raw/wtc_trees.json", "w")); json.dump(lamps, open("data/raw/wtc_lamps.json", "w")); print("trees", len(trees), "oculus points", len(out["oculus"]))
