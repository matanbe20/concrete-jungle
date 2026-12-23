"""Father Duffy Square: the red steps over the ticket booth as something people can climb, and level ground where the terrain survey took booth and statue for a hill.
Outline and height (16 ft) are the city's building survey; 27 steps (Architect Magazine). src/duffy.js draws them."""
import json, numpy as np, shapely
from config import *
BOOTH, TILE = 26177, (0, 2); C = np.array([60.98, 1190.07]); B0, B1, T1, T0 = (np.array(p) for p in ((-8.1, -5.), (1.2, -10.1), (9.4, 5.), (-3.3, 12.1)))  # bottom west, bottom east, top east, top west
G, H, N = 15.25, 4.88, 27; STATUE = np.array([55.1, 1176.6])
at = lambda s, t: C + (B0 + (B1 - B0) * s) * (1 - t) + (T0 + (T1 - T0) * s) * t  # s across from the west, t up the steps
quad = lambda t0=0., t1=1., s0=0., s1=1.: shapely.Polygon([at(s0, t0), at(s1, t0), at(s1, t1), at(s0, t1)])
region = lambda: quad(0, 1)
_z = None
def level(x, y, z):
    """Terrain without the hill: inside the zone, what the ground just outside it suggests, if that is lower."""
    global _z
    if _z is None: g = shapely.convex_hull(shapely.union(quad(), shapely.Point(*STATUE))).buffer(6.5); shapely.prepare(g); _z = (g, shapely.get_coordinates(shapely.segmentize(g.exterior, 1.5)), None)
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8"); b = _z[0].bounds; k = np.flatnonzero((x > b[0]) & (x < b[2]) & (y > b[1]) & (y < b[3])) if x.ndim == 1 else []
    if not len(k): return z
    k = k[shapely.contains_xy(_z[0], x[k], y[k])]
    if not len(k): return z
    from build_tiles import raw_z
    P = _z[1]; h = _z[2] if _z[2] is not None else raw_z(P[:, 0], P[:, 1]); globals()["_z"] = (_z[0], P, h); w = 1 / ((x[k, None] - P[:, 0]) ** 2 + (y[k, None] - P[:, 1]) ** 2 + .5) ** 1.5; z = np.array(z, "f8"); z[k] = np.minimum(z[k], (w * h).sum(1) / w.sum(1)); return z
def build(m, up):
    for i in range(N):
        a, b, h = i / N, (i + 1) / N, G + (i + 1) * H / N; m.poly(quad(a, b), "plaza", lambda x, y, h=h: np.full(len(x), h)); lo = (lambda x, y: up(x, y) - .4) if i == 0 else (lambda x, y, h=h: np.full(len(x), h - H / N))
        m.strip(shapely.LineString([at(0, a), at(1, a)]), "plaza", lo, lambda x, y, h=h: np.full(len(x), h))
def block(parts):
    """Plain upright blocks (outline of four corners, bottom, top) for walking into and clicking."""
    V, I = [], []
    for q, y0, y1 in parts:
        q = np.asarray(q); a = np.roll(q, -1, 0); q = q if (q[:, 0] * a[:, 1] - a[:, 0] * q[:, 1]).sum() > 0 else q[::-1]; n = len(V); V += [(*p, y) for y in (y0, y1) for p in q]; f = lambda a, b, c, d: I.extend([n + a, n + b, n + c, n + a, n + c, n + d]); f(4, 5, 6, 7); f(3, 2, 1, 0); [f(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    return np.array(V, "f8"), np.array(I)
def solid():
    """Only the high end of the booth and its glass sides are walls: from the south people walk up the steps."""
    P = [([at(0, .62), at(1, .62), at(1, 1), at(0, 1)], G - 1, G + .62 * H)]
    for s0, s1 in ((-.015, 0), (1, 1.015)): P += [([at(s0, t), at(s1, t), at(s1, t + .1), at(s0, t + .1)], G - 1, G + (t + .1) * H + .8) for t in np.arange(.1, .95, .1)]
    return block(P)
