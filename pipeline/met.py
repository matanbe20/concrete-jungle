"""Metropolitan Museum of Art, Fifth Avenue front: plaza, stairs, fountains and planting beds, shared by build_tiles.py and build_walks.py.
Frame: s metres uptown along the front, o metres out to the avenue, from the middle of the entrance block on the surveyed wall line.
The stairs follow the city's height survey (nested rectangles round a 6 m landing fit it within 0.09 m on average); fountains and beds are OpenStreetMap outlines.
-> src/met.json for the browser model"""
import json, numpy as np, shapely
C, W, U = np.array([1939.03, 3406.66]), np.array([.87267, -.48832]), np.array([.48832, .87267]); TILE = (3, 6)
K0, TOP, RISE, TER, HW = 3., 30.2, .1525, 3.9, 31.7  # half width of the landing, its height, one step, depth and half width of the terrace along the wall
PO, PZ = np.arange(0, 28), np.array([30.12, 30.05, 29.96, 29.86, 29.76, 29.66, 29.57, 29.46, 29.34, 29.18, 28.98, 28.75, 28.5, 28.23, 27.96, 27.69, 27.41, 27.14, 26.88, 26.65, 26.44, 26.27, 26.14, 26.05, 25.98, 25.94, 25.9, 25.87])  # surveyed profile down the middle
FOUNT, BEDS = [(-39.2, 12.2), (37.9, 12.)], [(-79.2, 11.2, 13.3, 11.7), (-57.4, 11.1, 13., 11.5), (56.5, 10.6, 13.2, 11.6), (78.1, 10.5, 13.2, 11.8)]
def world(g): return shapely.transform(g, lambda q: C + q[:, :1] * U + q[:, 1:2] * W)
def frame(x, y): p = np.stack([np.asarray(x) - C[0], np.asarray(y) - C[1]], -1); return p @ U, p @ W
def steps():  # outer edge of every tread with its height, top to bottom
    n = int((TOP - 26.2) / RISE); h = TOP - RISE * np.arange(n + 1); e = np.interp(-(h - RISE * .5), -PZ, PO); e = np.maximum(e, TER + .5); 
    for i in range(1, len(e)): e[i] = max(e[i], e[i - 1] + .36)
    return e, h
def level(s): return np.interp(s, [-156, -60, -30, 0, 60, 156], [24.72, 25.35, 25.85, 25.95, 26.05, 26.75])
def ground(x, y, Z): s, o = frame(x, y); return np.minimum(Z(x, y), level(s)) + .15  # the survey smears stairs and beds into mounds: the paving itself is flat
plaza = lambda: world(shapely.box(-156, -34, 156, 45)); stair = lambda e: shapely.box(-K0 - e, 0, K0 + e, e); terrace = shapely.box(-HW, -1, HW, TER)
beds = lambda: [shapely.box(s - w / 2, o - d / 2, s + w / 2, o + d / 2) for s, o, w, d in BEDS]; pools = lambda: [shapely.box(s - 6.95, o - 6.95, s + 6.95, o + 6.95) for s, o in FOUNT]
def solid(): return world(shapely.union_all([stair(steps()[0][-1]), terrace, *beds(), *pools()]))
def build(m, Z, drape, cells, tree, area):
    """paving with real treads people can climb"""
    up = lambda x, y: ground(x, y, Z); e, h = steps(); low = lambda x, y: ground(x, y, Z) - .4; flat = lambda v: (lambda x, y: np.full(len(x), v))
    def block(g, z, c="plaza", skirt=True, bottom=low):
        for p in shapely.get_parts(world(g)):
            if p.geom_type != "Polygon" or p.area < .01: continue
            m.poly(p, c, flat(z))
            if skirt:
                r = shapely.LineString(p.exterior.coords if p.exterior.is_ccw else p.exterior.coords[::-1]); m.strip(r, c, bottom, flat(z))
    hole = [stair(e[-1]), terrace, *beds(), *pools()]; drape(m, shapely.difference(area, world(shapely.union_all(hole))), "sidewalk", up, cells, tree)
    prev = terrace; block(terrace, TOP)
    for i, (d, z) in enumerate(zip(e, h)):
        g = stair(d); ring = shapely.difference(g, prev); prev = shapely.union(prev, g)
        for p in shapely.get_parts(ring):
            if p.area > .01: m.poly(world(p), "plaza", flat(z))
        q = np.array([[K0 + d, 0], [K0 + d, d], [-K0 - d, d], [-K0 - d, 0]]) if K0 + d > HW else np.array([[K0 + d, TER], [K0 + d, d], [-K0 - d, d], [-K0 - d, TER]]); lo = flat(h[i + 1]) if i + 1 < len(h) else low; m.strip(world(shapely.LineString(q)), "plaza", lo, flat(z))
    for b in beds(): block(b, float(level(b.centroid.x)) + .15 + .02, "plaza")
    for b in pools(): block(b, float(level(b.centroid.x)) + .15 + .48, "plaza")
def trees():  # London planes, five to a bed on a square grid turned 45 degrees (106 trees on the plaza less those mapped one by one)
    Q = [(s + a, o + b) for s, o, _, _ in BEDS for a, b in ((0, 0), (-4.1, -3.6), (4.1, -3.6), (-4.1, 3.6), (4.1, 3.6))]; p = C + np.array(Q)[:, :1] * U + np.array(Q)[:, 1:] * W; return np.column_stack([p, np.full(len(p), 13.), np.zeros(len(p)), np.full(len(p), 7.5)])
if __name__ == "__main__":
    from pathlib import Path
    e, h = steps(); Path("src/met.json").write_text(json.dumps(dict(c=C.tolist(), ang=float(np.arctan2(U[1], U[0])), k0=K0, ter=TER, hw=HW, e=e.round(3).tolist(), h=h.round(3).tolist(), fount=FOUNT, beds=BEDS, level=[[-156, -60, -30, 0, 60, 156], [24.72, 25.35, 25.85, 25.95, 26.05, 26.75]]))); print(len(h), "steps", e.round(2), h.round(2))
