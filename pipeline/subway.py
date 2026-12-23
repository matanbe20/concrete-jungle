"""Subway stairs in the pavement. Place, station and lines: the MTA's entrance list; exact spot, direction and width: OpenStreetMap where stairs are mapped, otherwise the way the opening fits the pavement.
Run (before build_tiles.py): uv run python pipeline/subway.py  -> data/work/subway.json. Rows: x, y of the middle of the top step, unit vector down the stairs, inner width, height of the pavement there and at the far end, station, lines, source of the direction"""
import json, gzip, re, numpy as np, shapely
from shapely import STRtree
from config import *
LEN, RIM, PAD = 5.0, .24, .55  # open part of the stairs, granite kerb around it, raised step in front
UP = {("125 St", "1"), ("Dyckman St", "1"), ("207 St", "1"), ("215 St", "1"), ("Marble Hill-225 St", "1")}  # the trains run overhead here
F = WORK / "subway.json"; _R = None
def rows():
    global _R
    if _R is None: _R = json.loads(F.read_text()) if F.exists() else []
    return _R
def quad(r, a=0., b=LEN, w=0.):
    p, d = np.array(r[:2]), np.array(r[2:4]); n = np.array([-d[1], d[0]]) * (r[4] / 2 + w); return shapely.Polygon([p + d * a - n, p + d * b - n, p + d * b + n, p + d * a + n])
def _u(L): return shapely.union_all(L) if len(L) else shapely.Polygon()
def region(box): return _u([q for q in (quad(r) for r in rows()) if q.intersects(box)])
def apron(box):
    """Paving round stairs that stand in a lawn, with a way to the nearest pavement."""
    return _u([shapely.from_wkt(r[12]) for r in rows() if len(r) > 12 and shapely.from_wkt(r[12]).intersects(box)])
def solid(box): return _u([q for q in (quad(r, -.1, LEN + RIM, RIM + .1) for r in rows()) if q.intersects(box)])
def clear(p, m=.5):
    """True where a thing of the street furniture may stand."""
    if not len(p) or not rows(): return np.ones(len(p), bool)
    T = STRtree([quad(r, -1.8, LEN + .3, .3 + m) for r in rows()]); k = np.ones(len(p), bool); k[np.unique(T.query(shapely.points(p[:, :2]), predicate="within")[0])] = False; return k
if __name__ == "__main__":
    import pickle, shapely.ops; from collections import Counter; from scipy.spatial import cKDTree; F.unlink(missing_ok=True)
    from build_tiles import Z
    S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); D = json.loads((RAW / "subway_osm.json").read_text()); M = json.loads((RAW / "mta_entrances.json").read_text()); Q = np.column_stack(to_m.transform([float(m["entrance_longitude"]) for m in M], [float(m["entrance_latitude"]) for m in M])) - (OX, OY)
    G = [json.loads(l)["geometry"] for l in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8")]; foot = shapely.make_valid(shapely.transform(shapely.from_geojson([json.dumps(g) for g in G if g]), lambda c: np.column_stack(to_m.transform(c[:, 0], c[:, 1])) - (OX, OY))); FT = STRtree(foot)
    E = D["ent"]; ET = cKDTree([e["p"] for e in E]); W = {}
    for w in D["ways"]:
        for k in (0, -1): W.setdefault(w["n"][k], []).append((w, w["p"] if k == 0 else w["p"][::-1]))
    RT, RG = S["road"]; XT, XG = S["inter"]; out, why, taken = [], Counter(), []
    seen = {}
    for m, q in zip(M, Q):  # one stair serving two stations is listed twice
        if not re.match("Stair|Escalator", m["entrance_type"]): continue
        k = tuple(np.round(q / 1.5).astype(int)); m["r"] = m["daytime_routes"].split(); seen.setdefault(k, (m, q)); seen[k][0]["r"] = list(dict.fromkeys(seen[k][0]["r"] + m["r"]))
    for m, q in seen.values():
        name = m["constituent_station_name"]
        if (m["stop_name"], m["daytime_routes"]) in UP: why["elevated station"] += 1; continue
        d, j = ET.query(q); e = E[j] if d < 12 else None; p = np.array(e["p"]) if e else q; way = None; wid = 1.75; src = 2; dirs = []
        for w, P in W.get(e["id"], []) if e else []:
            lay = float(re.sub(r"[^\d.-].*", "", w["t"].get("layer", "0")) or 0); st = w["t"]["highway"] == "steps"
            if lay > 0 or not (st or lay < 0 or w["t"].get("tunnel") == "yes"): continue
            v = shapely.get_coordinates(shapely.line_interpolate_point(shapely.LineString(P), min(4., shapely.LineString(P).length)))[0] - p
            if np.hypot(*v) > 1: dirs.append(v / np.hypot(*v)); src = 0 if st else 1; wid = float(np.clip(float(w["t"]["width"]), 1.4, 3.2)) if re.fullmatch(r"[\d.]+", w["t"].get("width", "")) else wid
        near = shapely.box(*(p - 25), *(p + 25)); rd = _u(RG[RT.query(near, predicate="intersects")]); rd = shapely.intersection(rd, near); gr = shapely.intersection(_u([g for k in ("grass", "bed") for g in S[k][1][S[k][0].query(near, predicate="intersects")]]), near); bd = shapely.intersection(_u(foot[FT.query(near, predicate="intersects")]), near)
        if not dirs:  # along the kerb, going down away from the crossing; across it only where nothing else fits
            if rd.is_empty: why["no street near"] += 1; continue
            c = shapely.boundary(rd); s = shapely.line_interpolate_point; near_line = min((l for l in shapely.get_parts(c)), key=lambda l: l.distance(shapely.Point(p))); t = near_line.project(shapely.Point(p)); a, b = (np.array(near_line.interpolate(max(0, min(near_line.length, t + o))).coords[0]) for o in (-3, 3)); u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
            i = XT.query_nearest(shapely.Point(p)); x = np.array(XG[i[0]].centroid.coords[0]) if len(i) else p - u; u = u if u @ (p - x) >= 0 else -u; dirs = [u, -u, np.array([-u[1], u[0]]), np.array([u[1], -u[0]])]
        best = None
        for k, u in enumerate(dirs):
            n = np.array([-u[1], u[0]])
            for a in np.arange(-5, 2.6, .5):
                for o in np.arange(-3.5, 3.6, .25):
                    for w in (wid, 1.45):
                        c = p + u * a + n * o; r = [*c, *u, w]; cost = abs(a) * .6 + abs(o) + (0, .6, 3, 3.2)[min(k, 3)] * (src == 2) + (wid - w) * 1.5
                        if best and cost >= best[0]: continue
                        z = quad(r, -PAD, LEN + RIM, RIM + .02); near_wall = z.distance(bd) < .22 if not bd.is_empty else False; cost += .9 * near_wall + (3 * z.intersection(gr).area / z.area if not gr.is_empty else 0)
                        if best and cost >= best[0]: continue
                        if z.distance(rd) < .3 or z.intersects(bd) or any(z.intersects(t) for t in taken): continue
                        e2 = c + u * LEN; dh = abs(float(np.diff(Z(np.array([c[0], e2[0]]), np.array([c[1], e2[1]])))[0])); cost += 4 * max(0, dh - .45)  # stairs across a steep bank look wrong and stick out
                        if dh > .9 or (best and cost >= best[0]): continue
                        best = (cost, r)
        if not best: why["inside a building" if bd.contains(shapely.Point(p)) else "no room on the pavement"] += 1; continue
        r = best[1]; taken.append(quad(r, -PAD - .8, LEN + RIM, RIM + .25)); a, b = np.array(r[:2]), np.array(r[:2]) + np.array(r[2:4]) * LEN; h = [float(v) + .15 for v in Z(np.array([a[0], b[0]]), np.array([a[1], b[1]]))]
        n = np.array([-r[3], r[2]]); c = a + np.array(r[2:4]) * 2.5; side = 1 if shapely.Point(c + n * 1.5).distance(rd) < shapely.Point(c - n * 1.5).distance(rd) else -1  # the lamps stand on the street side
        z = quad(r, -PAD, LEN + RIM, RIM); ap = []
        if not gr.is_empty and z.intersection(gr).area > .5:
            hard = shapely.difference(shapely.union(near, near), shapely.union_all([gr, bd])); q1 = shapely.Point(*(a - np.array(r[2:4]) * 1.8)); q2 = shapely.ops.nearest_points(q1, hard)[1] if not hard.is_empty else q1
            ap = [shapely.union_all([quad(r, -2.6, LEN + 1.2, 1.2), shapely.LineString([q1, q2]).buffer(1.4, cap_style="square")]).intersection(gr).simplify(.05).wkt]
        out.append([*np.round(r[:2], 2).tolist(), *np.round(r[2:4], 4).tolist(), round(r[4], 2), *np.round(h, 2).tolist(), side, name, " ".join(m["r"]), src, round(best[0], 1), *ap])
    F.write_text(json.dumps(out, separators=(",", ":"))); c = np.array([r[11] for r in out]); print("stairs", len(out), "direction from", Counter(("mapped stairs", "mapped passage", "pavement")[r[10]] for r in out), "left out", dict(why)); print("moved to fit, m: median", np.median(c), "90 %", np.percentile(c, 90).round(1), "| slopes over 5 %", sum(abs(r[5] - r[6]) > .25 for r in out), "| in a lawn", sum(len(r) > 12 for r in out), "| signs", len({(r[8], r[9]) for r in out}))
