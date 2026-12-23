"""The fronts of the Broadway theatres: which surveyed wall faces the street, from the names and places in OpenStreetMap (theatres_osm.py). Shows are invented. -> public/tiles/theatres.json"""
import re
src = open("pipeline/build_screens.py", encoding="utf8").read().split("out, owner, rng")[0]; exec(src)
R = json.loads((RAW / "theatres_osm.json").read_text(encoding="utf8"))
HOUSES = "Nederlander|Stephen Sondheim|New Amsterdam|New Victory|Belasco|Lyric|Hudson|Todd Haimes|Helen Hayes|Lyceum|St. James|Shubert|Broadhurst|Booth|Majestic|Gerald Schoenfeld|Bernard B. Jacobs|John Golden|Music Box|Imperial|Richard Rodgers|James Earl Jones|Lunt-Fontanne|Al Hirschfeld|Lena Horne|Barrymore|Longacre|Samuel J. Friedman|Walter Kerr|Eugene O'Neill|Ambassador|Winter Garden|Gershwin|Neil Simon|Broadway|August Wilson|Studio 54".split("|")
pick = {}
for r in R:
    n = (r.get("name") or "").replace(" Theatre", "").replace(" Theater", "")
    if n in HOUSES and "addr:street" in r and (n not in pick or len(r["p"]) > len(pick[n]["p"])): pick[n] = r
box = shapely.STRtree([shapely.Polygon(shapely.convex_hull(shapely.multipoints(V[vo[i]:vo[i + 1]][:, :2])).exterior) if vo[i + 1] - vo[i] > 3 and shapely.convex_hull(shapely.multipoints(V[vo[i]:vo[i + 1]][:, :2])).geom_type == "Polygon" else shapely.Point(-9e6, 0) for i in range(len(A))]); rows = []
for n in HOUSES:
    r = pick.get(n)
    if not r: print("not found", n); continue
    no, st = int(re.match(r"\d+", r["addr:housenumber"])[0]), r["addr:street"]; az = (61 if no % 2 == 0 else -119) if "Street" in st else (151 if no % 2 == 0 else -29); m = np.array([np.cos(np.radians(az)), np.sin(np.radians(az))]); t = np.array([-m[1], m[0]])
    P = np.array(r["p"]); poly = shapely.Polygon(P).buffer(0) if len(P) > 3 else shapely.Point(P[0]).buffer(9); front = P @ m
    best = None  # the lowest storey's wall that faces the street, inside the theatre's own width
    for i in box.query(poly):
        a = A[i]; hull[i] = shapely.convex_hull(shapely.multipoints(V[vo[i]:vo[i + 1]][:, :2])); inter = shapely.Polygon(hull[i].exterior).intersection(poly).area / poly.area
        if inter < .3 or a["h"] < 6: continue
        for w, Q, area in walls(i):
            if w @ m < .96 or Q[:, 2].min() > a["g"] + 3 or Q[:, 2].max() < a["g"] + 6: continue
            tw = np.array([-w[1], w[0]]); s0, s1, off = (Q[:, :2] @ tw).min(), (Q[:, :2] @ tw).max(), (Q[:, :2] @ w).max(); lo, hi = (max(s0, (P @ tw).min()), min(s1, (P @ tw).max())) if len(P) > 3 else (max(s0, P[0] @ tw - 11), min(s1, P[0] @ tw + 11))
            if hi - lo < 5: continue
            mid_ = w * off + tw * (lo + hi) / 2; far_ = poly.distance(shapely.Point(mid_))
            if far_ > (30 if n == "New Amsterdam" else 8): continue  # its entrance is a narrow lobby on 42nd Street, away from the auditorium
            score = mid_ @ m + min(hi - lo, 12) * .3
            if best is None or score > best[0]: best = (score, off, lo, hi, a, w, float(Q[:, 2].max()))
    if not best: print("no wall", n, r["c"]); continue
    _, off, lo, hi, a, w, top_ = best; c = w * off + np.array([-w[1], w[0]]) * (lo + hi) / 2
    rows.append([n, round(float(c[0]), 2), round(float(c[1]), 2), round(float(np.degrees(np.arctan2(w[1], w[0]))), 2), round(float(hi - lo), 1), round(float(a["g"]), 2), round(top_ - a["g"], 1), len(rows)]); print(n, no, st, "front", round(hi - lo, 1), "m, wall", round(top_ - a["g"], 1), "m, from map outline", round(poly.distance(shapely.Point(c)), 1), "bin", a["bin"])
(OUT / "theatres.json").write_text(json.dumps(rows, separators=(",", ":"))); print(len(rows), "theatres")
