"""The Brooklyn, Manhattan, Williamsburg, Queensboro and George Washington Bridges: surveyed road heights along each axis, the ground below and the streets that pass under the approaches.
-> src/bridges.json. src/bridges.js builds the bridges from it; build_tiles.py leaves these decks out of the ground tiles. Run after build_tiles.py."""
import json, numpy as np, shapely
from config import *
# ramp: beyond this point, in simplified Brooklyn, the approach comes straight down to the ground
# a, b: tower centres [east, north] (OpenStreetMap). zone: stretch along the axis, metres from tower a, where the bridge runs straight. w: half width taken out of the tiles
BR = {"brooklyn": dict(a=(-734.2, -4922.7), b=(-1070.6, -4571.3), zone=(-620, 1080), w=14.2, ramp=-470), "manhattan": dict(a=(-318.7, -4810.4), b=(-492.1, -4400.0), zone=(-860, 1185), w=22.5, ramp=-720), "gwb": dict(a=(2264.8, 11598.0), b=(3297.4, 11332.1), zone=(-260, 1312), w=20.5),
    "williamsburg": dict(a=(916.2, -3779.7), b=(1369.3, -3961.3), zone=(-720, 750), w=21.5), "queensboro": dict(a=(2239.7, 1160.5), b=(2980.7, 738.3), zone=(-150, 1000), w=16.5)}
for v in BR.values():
    v["a"], v["b"] = np.array(v["a"]), np.array(v["b"]); v["L"] = float(np.hypot(*(v["b"] - v["a"]))); v["X"] = (v["b"] - v["a"]) / v["L"]; v["Y"] = np.array([v["X"][1], -v["X"][0]])
def so(v, x, y): d = np.column_stack([x, y]) - v["a"]; return d @ v["X"], d @ v["Y"]
def zone(v, w=None):
    w = w or v["w"]; s0, s1 = v["zone"]; return shapely.Polygon([v["a"] + v["X"] * s + v["Y"] * o for s, o in ((s0, -w), (s1, -w), (s1, w), (s0, w))])
def cut(G, tell=False):
    """Take the bridge decks out of a layer: only shapes that run along the axis, not the streets that cross below."""
    G = np.array(G, object); hit = np.zeros(len(G), bool)
    for v in BR.values():
        z = zone(v)
        for i in shapely.STRtree(G).query(z, predicate="intersects"):
            q = shapely.intersection(shapely.make_valid(G[i]), z)
            if q.area > 0 and np.ptp(so(v, *shapely.get_coordinates(q).T)[0]) > 250: G[i] = shapely.union_all([p for p in shapely.get_parts(shapely.difference(shapely.make_valid(G[i]), z)) if p.area > 15]); hit[i] = True  # slivers left beside the deck would float
    return (G, hit) if tell else G
def main():
    import pickle; S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); _, sp, sz = S["bspot"]; m = json.loads((WORK / "dem.json").read_text()); D = np.load(WORK / "dem.npy"); out = {}
    Z = lambda x, y: D[np.clip(((m["y1"] - np.asarray(y)) / m["res"]).astype(int), 0, D.shape[0] - 1), np.clip(((np.asarray(x) - m["x0"]) / m["res"]).astype(int), 0, D.shape[1] - 1)]
    B = np.load(WORK / "buildings.npz"); A = json.loads((WORK / "buildings.json").read_text())
    for n, v in BR.items():
        s, o = so(v, *sp.T); s0, s1 = v["zone"]; L = v["L"]; k = (np.abs(o) < v["w"] - 2) & (s > s0 - 80) & (s < s1 + 80); s, o, h = s[k], o[k], sz[k]; T = np.arange(s0, s1 + 1, 10.)
        def fit(a, b, lo, hi):  # the heights of one roadway: drop points of streets below, then smooth over about 40 m
            c = (np.abs(o) >= a) & (np.abs(o) < b) & (h > np.interp(s, lo[0], lo[1])) & (h < np.interp(s, hi[0], hi[1])); q = np.argsort(s[c]); x, y = s[c][q], h[c][q]
            if n == "gwb": x, y = np.r_[(L - x)[::-1][:np.sum(L - x < x.min())], x], np.r_[y[::-1][:np.sum(L - x < x.min())], y]  # the city's survey ends at the state line; the bridge is symmetric
            q = np.argsort(x); f = np.interp(T, x[q], y[q]); g = np.exp(-.5 * (np.arange(-4, 5) / 1.8) ** 2); f = np.convolve(np.pad(f, 4, "edge"), g / g.sum(), "valid"); print(n, "heights", len(x), "worst miss m", np.abs(np.interp(x, T, f) - y)[(x > s0) & (x < s1)].max().round(2)); return f
        if n == "manhattan": ys = [fit(6, 20, ([-800, 1200], [15, 15]), ([0, 1], [99, 99])), fit(0, 5, ([-700, 1200], [15, 15]), ([0, 1], [99, 99]))]
        elif n == "brooklyn": ys = [fit(0, 12.6, ([-480, -300, 0, 500, 700, 760, 1100], [20, 22, 30, 30, 26, 18, 14.5]), ([0, 1], [99, 99]))]
        elif n == "williamsburg": ys = [fit(0, 6, ([0, 1], [12, 12]), ([-700, 0, 500, 560, 620, 760], [60, 60, 60, 37, 35.2, 33]))]
        elif n == "queensboro":
            M = ([-200, -120, 0, 130, 380, 600, 730, 880, 980, 1080], [34.5, 38, 43, 45.8, 48, 47.5, 45.9, 40, 37.8, 33.8]); ys = [fit(0, 5, M, ([0, 1], [99, 99])), fit(0, 5, ([0, 1], [24, 24]), M)]  # upper and lower roadway
        else: ys = [fit(0, 5, ([0, 1], [60, 60]), ([0, 1], [99, 99]))]
        ax = lambda q: v["a"] + np.asarray(q)[:, None] * v["X"]; G = np.max([Z(*(ax(T) + e * v["Y"]).T) for e in (0,)], 0); wet = shapely.union_all([p for p in S["water"][1] if p.intersects(zone(v))]); inw = shapely.contains_xy(wet, *ax(T).T); G = np.where(inw, -4, G)
        if "ramp" in v: ys = [np.where(T < v["ramp"], np.interp(T, [s0, v["ramp"]], [G[0] + .15, np.interp(v["ramp"], T, y)]), y) for y in ys]
        cr = []
        for lay in ("road", "inter"):
            t, g = S[lay]
            for i in t.query(zone(v, 13), predicate="intersects"):
                q = shapely.get_coordinates(shapely.intersection(shapely.make_valid(g[i]), zone(v, 13)))
                if len(q): a = so(v, *q.T)[0]; cr.append((float(a.min()) - 2.5, float(a.max()) + 2.5))
        cr.sort(); mg = []
        for a, b in cr:
            if mg and a < mg[-1][1] + 3: mg[-1][1] = max(b, mg[-1][1])
            else: mg.append([a, b])
        for i in range(len(A)):
            p = np.array([A[i]["x"], A[i]["n"]]); a, b = so(v, *p[:, None])
            if abs(b[0]) < 13 and s0 < a[0] < s1: print("  building in the way", n, i, A[i]["a"], "h", round(A[i]["h"], 1), "s", int(a[0]), "o", round(b[0], 1))
        out[n] = dict(c=[round(float(v["a"][0]), 2), round(float(-v["a"][1]), 2)], ang=round(float(np.arctan2(v["X"][1], v["X"][0])), 6), L=round(L, 2), s0=s0, s1=s1, y=[[round(float(q), 2) for q in y] for y in ys], g=[round(float(q), 1) for q in G], cross=[[round(a, 1), round(b, 1)] for a, b in mg])
        print(n, "streets below", out[n]["cross"], "\n  ground", out[n]["g"][::6], "\n  road", out[n]["y"][0][::6])
    (ROOT / "src" / "bridges.json").write_text(json.dumps(out, separators=(",", ":")))
if __name__ == "__main__": main()
