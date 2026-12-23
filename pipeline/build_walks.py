"""Where people can walk: for each side of each street, the strip between the surveyed curb and the first wall, lawn or water, every 3 m.
-> data/work/walks.json {tile: {segment: [[side, start m, [near, far, ...] in dm from the centerline]]}}. Run after build_tiles.py, before export_raw.py."""
import concurrent.futures as cf, json, pickle, sys, time, numpy as np, shapely
from shapely import STRtree
from config import *
import met, library, washington, duffy, terminal, hudson, subway, rock
MET = shapely.union_all([met.plaza(), library.region(), washington.region()]); STEP, D = 3., .4; TS = 512
SQUARE = [([[-84, 796], [92, 1389]], 14), ([[-143, 846], [219, 1494]], 14)]; line = lambda a, b, o: [(met.C + s * met.U + o * met.W).round(1).tolist() for s in (a, b)]
SQUARE += [(line(-150, 150, 24.5), 4), (line(-28, 28, 13), 9)]  # the Met: along the plaza, and people on its steps  # Times Square plazas: lines down the middle
LIB = lambda a, b, w: [(library.C + u * library.U + w * library.W).round(1).tolist() for u in (a, b)]
SQUARE += [(LIB(-54, 15, 63), 4), (LIB(18, 58, 63), 4), (LIB(-10, 14, 54.5), 3)]  # the Public Library's terrace, and people on its steps
WSQ = lambda *P: [(washington.C + x * washington.X + z * washington.ZZ).round(1).tolist() for x, z in P]
SQUARE += [(WSQ((0, -14), (0, 40)), 5), (WSQ(*[(washington.F[0] + 18.5 * np.cos(a), washington.F[1] + 18.5 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 25)]), 6), (WSQ((-60, 54.3), (-22, 54.3)), 3), (WSQ((20, 54.3), (60, 54.3)), 3)]  # Washington Square: through the arch, round the fountain, the paths either side
SQUARE += [([duffy.at(.5, 0).tolist(), duffy.at(.5, 1.03).tolist()], 5.5)]  # the red steps in Duffy Square
ROCK = lambda a, b, w: ([rock.at(np.array([p[0]]), np.array([p[1]]))[0].round(1).tolist() for p in (a, b)], w)
SQUARE += [ROCK((-14, -30), (-14, 31), 12), ROCK((36, 6.2), (97, 6.6), 4), ROCK((36, -5.6), (97, -5.5), 4), ROCK((-8, 23), (34, 23), 5), ROCK((-8, -22), (34, -22), 4), ROCK((35.3, -20), (35.3, 22), 3), ROCK((97, 71), (97, 89), 4)]  # Rockefeller Plaza round the rink, the Channel Gardens, Atlas's forecourt
SHORE = len(SQUARE); SQUARE += hudson.strolls() if __name__ == "__main__" or (WORK / "hudson.pkl").exists() else []
def init():
    global S, ROOF, STOOP; STOOP = STRtree(shapely.polygons(np.load(WORK / "stoops.npy")))
    S = pickle.load(open(WORK / "tiles_state.pkl", "rb")); B = np.load(WORK / "buildings.npz"); V, I, vo, io = B["V"], B["I"], B["vo"], B["io"]
    t = (I.astype("i8") + np.repeat(vo[:-1], np.diff(io))).reshape(-1, 3); a, b, c = V[t[:, 0], :2], V[t[:, 1], :2], V[t[:, 2], :2]
    k = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])) > .1; ROOF = STRtree(shapely.polygons(np.stack([a[k], b[k], c[k], a[k]], 1).astype("f8")))
def blocked(P):  # everything people cannot stand on around these streets (they run past their tile), prepared for fast point tests
    if not P: return []
    a = np.concatenate(P); box = shapely.box(*(a.min(0) - 60), *(a.max(0) + 60)); L = []
    for T in (S["road"][0], ROOF, *(S[n][0] for n in ("water", "lake", "grass", "bed", "pool", "court"))):
        g = T.geometries[T.query(box, predicate="intersects")]
        if len(g): u = shapely.union_all(shapely.intersection(shapely.make_valid(g), box)); u = shapely.difference(u, MET) if T is S["grass"][0] else shapely.difference(u, shapely.union(washington.opening(), duffy.quad())) if T is ROOF else u; u = shapely.difference(u, hudson.state()["fixed"]) if T is S["water"][0] and hudson.ZONE.intersects(box) else u; shapely.prepare(u); L.append(u)
    g = shapely.union_all([met.solid(), library.solid(), washington.solid(), shapely.Point(*duffy.STATUE).buffer(2.6), shapely.Polygon([terminal.en(*p) for p in ((-3, -14.5), (88.6, -14.5), (88.6, 0), (-3, 0))]), shapely.Polygon([terminal.en(*p) for p in ((36, -46.5), (50.8, -46.5), (50.8, -89.5), (36, -89.5))])]); g = shapely.union_all([g, subway.solid(box), rock.solid(), *STOOP.geometries[STOOP.query(box)]]); shapely.prepare(g); return L + [g]
def side(P, f, w, o, reach, L, wide=9):
    d = np.diff(P, axis=0); l = np.hypot(*d.T); s = np.concatenate([[0], np.cumsum(l)]); n = int(s[-1] // STEP)
    if n < 5: return []
    q = np.arange(n + 1) * STEP; i = np.clip(np.searchsorted(s, q, "right") - 1, 0, len(l) - 1); u = d[i] / l[i, None]; p = P[i] + u * (q - s[i])[:, None]
    off = f * np.arange(max(0, w / 2 - 3), w / 2 + reach, D) - o; pt = (p[:, None] + off[None, :, None] * np.stack([u[:, 1], -u[:, 0]], -1)[:, None]).reshape(-1, 2); bad = np.zeros(len(pt), bool)
    for m in (0, -1, 1) if wide > 9 else (0,):  # plazas hold statues and kiosks thinner than a step: look every metre
        v = pt + m * np.repeat(u, len(off), 0)
        for g in L: r = np.nonzero(~bad)[0]; bad[r] = shapely.intersects_xy(g, v[r, 0], v[r, 1])
    ok = ~bad.reshape(n + 1, -1); ok = ok[:, 1:-1] & ok[:, :-2] & ok[:, 2:]; off = off[1:-1] * 10; out = []; cur = None  # 0.4 m clear on both sides
    for k in range(n + 1):
        e = np.flatnonzero(np.diff(np.r_[0, ok[k].astype(int), 0])).reshape(-1, 2); e = [r for r in e if r[1] - r[0] >= 3]; v = None
        if e: a, b = e[0] if wide == 9 else max(e, key=lambda r: r[1] - r[0]); v = (off[a], off[min(b - 1, a + wide)])
        if cur and v and abs(v[0] - cur[2][-2]) < 12: cur[2] += v
        else: cur = [f, k * STEP, list(v)] if v else None; out += [cur] if cur else []
    return [[f, a, [int(round(x)) for x in r]] for f, a, r in out if len(r) >= 12]
def tile(k):
    G = json.loads((WORK / "tiles" / f"{k[0]}_{k[1]}.json").read_text()); o = {}; SQ = [(p, w, n >= SHORE) for n, (p, w) in enumerate(SQUARE) if (p[0][0] // TS, p[0][1] // TS) == tuple(k)]; L = blocked([np.array(s["p"], "f8") for s in G if s["t"] == "1"] + [np.array(p, "f8") for p, _, _ in SQ])
    for i, s in enumerate(G):
        if s["t"] == "1" and s["w"] >= 5: o[i] = [r for f in (1, -1) for r in side(np.array(s["p"], "f8"), f, s["w"], s["o"], 9, L)]
    sq = [dict(p=p, t="st" if h else "sq", w=0, o=0, wk=[r for f in (1, -1) for r in side(np.array(p, "f8"), f, 0, 0, w, L[:-1] if w == 9 else L, 40)]) for p, w, h in SQ]
    return f"{k[0]}_{k[1]}", o, sq
if __name__ == "__main__":
    t0 = time.time(); T = json.loads((WORK / "tiles.json").read_text())
    with cf.ProcessPoolExecutor(6, initializer=init) as ex: R = list(ex.map(tile, T, chunksize=4))
    (WORK / "walks.json").write_text(json.dumps({k: {"wk": o, "sq": q} for k, o, q in R}, separators=(",", ":"))); L = [r for _, o, q in R for v in [*o.values(), *(s["wk"] for s in q)] for r in v]
    print("walkable strips", len(L), "km", round(sum(len(r[2]) / 2 * STEP for r in L) / 1000), "median width m", np.median([(abs(r[2][j + 1] - r[2][j])) / 10 for r in L for j in range(0, len(r[2]), 2)]), round(time.time() - t0), "s")
