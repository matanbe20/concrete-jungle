"""Park and street details from OpenStreetMap (ODbL), read from the BBBike New York extract: benches, rocks, flower beds, shrubs, lamps, statues, fountains, hedges, fences, hydrants, and the grounds of Liberty Island -> data/raw/park_osm.json
Run with: uv run --with osmium python pipeline/park_download.py"""
import collections, json, sys, urllib.request, osmium
from config import *
SRC = RAW / "nyc.osm.pbf"; URL = "https://download.bbbike.org/osm/bbbike/NewYork/NewYork.osm.pbf"
if not SRC.exists(): SRC.write_bytes(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "manhattan3d-pipeline"})).read())
W, S, E, N = -74.050, 40.683, -73.905, 40.882; LI = (-74.0478, 40.6876, -74.0425, 40.6914)
PT = dict(amenity={"bench", "fountain", "waste_basket", "drinking_water", "bicycle_parking"}, highway={"street_lamp"}, natural={"stone", "rock", "shrub", "tree"}, historic={"memorial", "monument"}, tourism={"artwork"}, leisure={"picnic_table", "playground"}, emergency={"fire_hydrant"}, barrier={"bollard"}, man_made={"flagpole"})
WY = dict(natural={"bare_rock", "scrub", "shrubbery", "stone", "sand", "beach"}, landuse={"flowerbed", "grass"}, leisure={"garden", "playground", "swimming_pool"}, amenity={"fountain", "bench"}, barrier={"hedge", "fence", "wall", "retaining_wall"}, tourism={"artwork"}, historic={"memorial", "monument"}, man_made={"bridge", "pier"}, highway={"footway", "path", "pedestrian", "service", "steps"})
hit = lambda t, D: next((f"{k}={t[k]}" for k in D if t.get(k) in D[k]), None); out, cnt = [], collections.Counter()
inside = lambda b, x, y: b[0] < x < b[2] and b[1] < y < b[3]; KEEP = ("name", "height", "width", "species", "leaf_type", "direction", "artwork_type", "area", "surface", "material", "bridge", "layer")
for o in osmium.FileProcessor(str(SRC)).with_areas().with_filter(osmium.filter.KeyFilter(*set(PT) | set(WY))):
    t = dict(o.tags)
    if o.is_node():
        k = hit(t, PT); x, y = o.location.lon, o.location.lat
        if not k or not inside((W, S, E, N), x, y) or k == "natural=tree" and not inside(LI, x, y): continue
        g = [x, y]
    elif o.is_way() and not o.is_closed() or o.is_way() and hit(t, WY) and hit(t, WY).split("=")[0] in ("barrier", "highway") and t.get("area") != "yes":
        k = hit(t, WY)
        if not k: continue
        try: g = [[round(n.lon, 7), round(n.lat, 7)] for n in o.nodes]
        except osmium.InvalidLocationError: continue
        if len(g) < 2 or not inside((W, S, E, N), *g[0]) or k.startswith("highway") and not (inside(LI, *g[0]) or k == "highway=steps"): continue
    elif o.is_area():
        k = hit(t, WY)
        if not k or k.split("=")[0] in ("barrier", "highway") and t.get("area") != "yes" and not k.endswith("pedestrian"): continue
        try: g = [[[[round(n.lon, 7), round(n.lat, 7)] for n in r]] + [[[round(n.lon, 7), round(n.lat, 7)] for n in h] for h in o.inner_rings(r)] for r in o.outer_rings()]
        except osmium.InvalidLocationError: continue
        if not g or not inside((W, S, E, N), *g[0][0][0]) or k.startswith("highway") and not inside(LI, *g[0][0][0]): continue
        k = "area:" + k
    else: continue
    out.append([k, {a: t[a] for a in KEEP if a in t}, g]); cnt[k] += 1
(RAW / "park_osm.json").write_text(json.dumps(out, separators=(",", ":"))); print(len(out), (RAW / "park_osm.json").stat().st_size >> 10, "kB"); print(cnt.most_common())
