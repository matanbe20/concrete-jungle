"""Grand Central's upper terrace and the Park Avenue Viaduct: heights of the roadway (survey points) and the outline of the terrace, for src/terminal.js -> src/terminal.json. Run after build_tiles.py.
Frame: u along 42nd Street from the terminal's southwest corner (east), d away from the street (north)."""
import json, pickle, numpy as np, shapely
from config import *
GCT, VIADUCT, TERRACE, TILE = 39798, "12350002254.0", "12350002365.0", (1, 0); O = np.array([652.52, 458.93]); CA, SA = .87455, .48494; FACE = -13.7  # outer edge of the shops under the terrace
ud = lambda x, y: ((np.asarray(x) - O[0]) * CA - (np.asarray(y) - O[1]) * SA, (np.asarray(x) - O[0]) * SA + (np.asarray(y) - O[1]) * CA)
en = lambda u, d: O + np.array([u * CA + d * SA, -u * SA + d * CA])
ZONE = shapely.Polygon([en(*p) for p in ((-20, -192), (112, -192), (112, 87.5), (-20, 87.5))])
def podium():
    """The shops under the terrace, which the building survey leaves out: a block for walking into."""
    from duffy import block
    return block([([en(-2.6, FACE), en(88.2, FACE), en(88.2, -.45), en(-2.6, -.45)], 12., 22.1), ([en(36.8, -47), en(50, -47), en(50, -51), en(36.8, -51)], 13., 22.), ([en(36.8, -85), en(50, -85), en(50, -89), en(36.8, -89)], 13., 23.), ([en(37.6, -51), en(49.2, -51), en(49.2, -85), en(37.6, -85)], 13., 22.)])
def main():
    import build_tiles as B; S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); _, xy, z = S["bspot"]; g, P = B.load("roadbed"); T = {}
    for n, i in (("via", VIADUCT), ("ter", TERRACE)):
        q = max((g[k] for k in range(len(g)) if P[k]["source_id"] == i), key=lambda p: p.area); k = S["bspot"][0].query(q.buffer(12), predicate="intersects"); X, H = xy[k], z[k]
        def zd(x, y, X=X, H=H): D = (np.asarray(x)[:, None] - X[None, :, 0]) ** 2 + (np.asarray(y)[:, None] - X[None, :, 1]) ** 2; w = 1 / (D + 60) ** 1.5; return np.maximum((w * H).sum(1) / w.sum(1), B.Z(x, y) + .03)
        T[n] = (q, zd)
    beside = [g[k] for k in range(len(g)) if P[k]["source_id"] == "12350001078.0"]; q = T["ter"][0]; q = shapely.union_all([q, max(beside, key=lambda p: p.area)]).buffer(.4, join_style="mitre").buffer(-.4, join_style="mitre"); T["ter"] = (q, T["ter"][1])  # the strip along the east side is raised too
    q, zd = T["via"]; D = np.arange(-10, -190, -4.); A = np.array([en(43.4, d) for d in D]); out = dict(d0=-10, step=-4, y=zd(*A.T).round(2).tolist(), g=B.Z(*np.array([en(33.5, d) for d in D]).T).round(2).tolist(), ge=B.Z(*np.array([en(54, d) for d in D]).T).round(2).tolist())
    c = shapely.get_coordinates(q); u, d = ud(*c.T); out["edge"] = [[round(float(d0), 1), round(float(u[(d > d0 - 4) & (d < d0 + 4)].min()), 2) if ((d > d0 - 4) & (d < d0 + 4)).any() else None, round(float(u[(d > d0 - 4) & (d < d0 + 4)].max()), 2) if ((d > d0 - 4) & (d < d0 + 4)).any() else None] for d0 in range(-20, -190, -20)]; print("viaduct edges", out.pop("edge")); print("deck", out["y"], "\nground west", out["g"], "\nground east", out["ge"])
    q, zd = T["ter"]; L = []
    for r in (r for p in shapely.get_parts(q) for r in (p.exterior, *p.interiors)):
        c = np.asarray(shapely.segmentize(shapely.simplify(r, .12), 9.).coords); u, d = ud(*c.T); h = zd(*c.T); k = (d < 88) & (u > -25) & (u < 115); run = []
        for i in range(len(c)):
            if k[i]: run.append([round(float(u[i]), 2), round(float(d[i]), 2), round(float(h[i]), 2)])
            elif run: L.append(run); run = []
        if run: L.append(run)
    out["rim"] = L; print("terrace rim", [(len(r), r) for r in L]); (ROOT / "src" / "terminal.json").write_text(json.dumps(out, separators=(",", ":")))
if __name__ == "__main__": main()
