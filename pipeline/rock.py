"""Rockefeller Center's sunken plaza, its stairs and the Channel Gardens as real ground. Outlines: OpenStreetMap (rink, gardens, flagpoles standing round the rim); floor height: lidar (15.7 m, plaza about 20.3 m).
Frame: s from Prometheus towards Fifth Avenue, o uptown. src/rock.js draws walls, fountain, rink and flags. Run: uv run python pipeline/rock.py  -> src/rock.json"""
import json, numpy as np, shapely
from config import *
C = np.array([597., 1141.]); U = np.array([.87455, -.48494]); V = np.array([.48494, .87455]); TILE = (1, 2)
S0, S1, O0, O1 = -1.0, 28.6, -18.7, 19.0; T0, T1, A0, A1 = 26.2, 33.6, -8.2, 8.4; F, N = 15.75, 27; GARDEN = (36.6, 84.2, -3.0, 3.8); BEDS = ((-.1, 28.4, 27.1, 31.5), (-.1, 26.2, -28.9, -24.1))
at = lambda s, o: C + np.asarray(s)[..., None] * U + np.asarray(o)[..., None] * V
box = lambda s0, s1, o0, o1: shapely.Polygon(at(np.array([s0, s1, s1, s0], "f8"), np.array([o0, o0, o1, o1], "f8")))
so = lambda x, y: ((np.asarray(x) - C[0]) * U[0] + (np.asarray(y) - C[1]) * U[1], (np.asarray(x) - C[0]) * V[0] + (np.asarray(y) - C[1]) * V[1])
stairs = lambda: box(S1, T1, A0, A1)
region = lambda: shapely.union(box(S0, S1, O0, O1), box(S1 - .01, T1, A0, A1))
paved = lambda: shapely.union_all([box(*GARDEN), *(box(*b) for b in BEDS)])
solid = lambda: shapely.union_all([region().buffer(.9, join_style="mitre"), box(GARDEN[0] - .3, GARDEN[1] + .3, GARDEN[2] - .4, GARDEN[3] + .4), *(box(*b).buffer(.3) for b in BEDS), shapely.Point(*at(-5.4, .3)).buffer(4.6), shapely.Point(716, 1168).buffer(3.4)])
def trees():  # the two mapped rows in the long beds north and south of the rink
    p = np.vstack([at(np.linspace(2, 26, 6), np.full(6, 29.3)), at(np.linspace(2, 24, 6), np.full(6, -26.5))]); return np.column_stack([p, np.full(12, 3.), np.full(12, 3.), np.zeros(12)])
_z = None
def level(x, y, z):
    """The lidar shows the pit as a smooth bowl: the plaza runs level up to its rim instead."""
    global _z
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8")
    if x.ndim != 1 or not len(x) or x.max() < 560 or x.min() > 660 or y.max() < 1080 or y.min() > 1200: return z
    s, o = so(x, y); k = np.flatnonzero((s > S0 - 6) & (s < T1 + 4) & (o > O0 - 7) & (o < O1 + 7))
    if not len(k): return z
    if _z is None:
        from build_tiles import raw_z
        P = shapely.get_coordinates(shapely.segmentize(box(S0 - 6, T1 + 4, O0 - 7, O1 + 7).exterior, 1.5)); _z = (P, raw_z(P[:, 0], P[:, 1]))
    P, h = _z; z = np.array(z, "f8")
    for q in np.array_split(k, len(k) // 4000 + 1): w = 1 / ((x[q, None] - P[:, 0]) ** 2 + (y[q, None] - P[:, 1]) ** 2 + .5) ** 1.5; z[q] = (w * h).sum(1) / w.sum(1)
    return z
def build(m, up):
    flat = lambda h: (lambda x, y: np.full(len(x), h)); top = float(up(*at(np.array([T1 + .3]), np.array([0.])).T)[0]); m.poly(shapely.difference(box(S0, S1, O0, O1), box(T0, S1 + 1, A0, A1)), "plaza", flat(F))
    for i in range(N):
        a, b, h = T0 + (T1 - T0) * i / N, T0 + (T1 - T0) * (i + 1) / N, F + (top - F) * (i + 1) / N; m.poly(box(a, b, A0, A1), "granite", flat(h)); m.strip(shapely.LineString([at(a, A1), at(a, A0)]), "granite", flat(h - (top - F) / N), flat(h))
if __name__ == "__main__":
    from build_tiles import Z
    D = json.loads((RAW / "rock_osm.json").read_text()); g = lambda s, o: float(Z(*at(np.array([s]), np.array([o])).T)[0]) + .15; f = []
    for d in D:
        if d["t"].get("man_made") == "flagpole": s, o = so(*d["p"]); f += [[round(float(s), 1), round(float(o), 1), round(g(s, o), 2)]] if S0 - 4 < s < S1 + 3 and O0 - 3 < o < O1 + 3 else []
    r = [np.stack(so(*np.array(d["p"]).T), 1).round(2).tolist() for d in D if d["k"] == "w" and d["t"].get("natural") == "water" and shapely.Polygon(d["p"]).within(box(*GARDEN).buffer(1))]
    out = dict(c=C.tolist(), u=U.tolist(), v=V.tolist(), pit=[S0, S1, O0, O1], stairs=[T0, T1, A0, A1], floor=F, top=round(g(T1 + .3, 0) , 2), garden=GARDEN, beds=BEDS, flags=f, pools=[[min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)] for q in r],
        rim=[[s, o, round(g(s, o), 2)] for s in np.linspace(S0, T1, 8).round(2).tolist() for o in (O0, 0, O1)], slope=[[s, round(g(s, 0), 2)] for s in range(34, 102, 4)], tree=[-5.4, .3, round(g(-5.4, .3), 2)], atlas=[716, 1168, round(float(Z(np.array([716.]), np.array([1168.]))[0]) + .15, 2)])
    (ROOT / "src/rock.json").write_text(json.dumps(out, separators=(",", ":"))); print("flags", len(f), "pools", len(r), "plaza", out["top"], out["rim"][:6], out["slope"][:4], "tree", out["tree"], "atlas", out["atlas"])
