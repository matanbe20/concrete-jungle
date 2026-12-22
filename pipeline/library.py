"""New York Public Library, Fifth Avenue front: raised terrace, the two flights of steps, sidewalk. Shared by build_tiles.py and build_walks.py.
Frame: u metres uptown, w out to the avenue, from the middle of the surveyed building. Terrace height, its edge and both flights' positions follow the city's height survey;
the survey smooths the steps, so the number of risers is counted from photographs. -> src/library.json"""
import json, numpy as np, shapely
C, U, W = np.array([285.92, 527.33]), np.array([.480317, .877095]), np.array([.877095, -.480317]); TILES = ((0, 0), (0, 1))
A, B, MID, TER, FLOOR, EDGE, FOOT = -57.2, 61., 2.2, 24.62, 26.5, 67.4, 57.6  # terrace from A to B along the front, axis of the entrance, terrace and portico heights, terrace edge, foot of the main flight
R1, T1, N1, H1 = (FLOOR - TER) / 12, .5, 12, 14.2; R2, T2, N2, H2 = .155, .38, 10, 14.4  # riser, tread, steps and half width of the main and the lower flight
SU = list(range(-72, 80, 8)); SZ = [23.52, 23.55, 23.58, 23.64, 23.71, 23.68, 23.63, 23.57, 23.52, 23.49, 23.40, 23.29, 23.16, 23.02, 22.90, 22.76, 22.55, 22.41, 22.19]  # surveyed sidewalk 10 m out from the terrace edge
SOLID = [(MID + s * 16.1, 66.1, 1.6, 2.7) for s in (-1, 1)] + [(MID + s * 15.6, 57., 1.1, 1.1) for s in (-1, 1)] + [(-38., 60.5, 1.7, 1.7), (42.4, 60.5, 1.7, 1.7)] + [(MID + s * 17.75, 43.6, 2.6, 2.4) for s in (-1, 1)]
world = lambda g: shapely.transform(g, lambda q: C + q[:, :1] * U + q[:, 1:2] * W)
def frame(x, y): p = np.stack([np.asarray(x) - C[0], np.asarray(y) - C[1]], -1); return p @ U, p @ W
walk = lambda x, y: np.interp(frame(x, y)[0], SU, SZ)
region = lambda: world(shapely.union(shapely.box(A, 40, B, 76), shapely.box(-70, EDGE, 72, 76)))
def solid(): return world(shapely.union_all([shapely.box(u - a, w - b, u + a, w + b) for u, w, a, b in SOLID] + [shapely.box(A - .5, EDGE - .5, MID - H2, EDGE + .4), shapely.box(MID + H2, EDGE - .5, B + .5, EDGE + .4), shapely.box(A - .4, 40, A + .1, EDGE), shapely.box(B - .1, 40, B + .4, EDGE)]))
def build(m, box, drape, cells, tree, area):
    flat = lambda v: (lambda x, y: np.full(len(x), v)); step = lambda v: (lambda x, y: np.maximum(v, walk(x, y)))
    def put(g, z):
        for u in np.arange(-80, 80, 4.):  # short pieces: the lowest treads die into a sloping sidewalk
            for p in shapely.get_parts(shapely.intersection(world(shapely.intersection(g, shapely.box(u, 0, u + 4, 90))), box)):
                if p.geom_type == "Polygon" and p.area > .005: m.poly(p, "plaza", z)
    def riser(a, b, lo, hi):
        for l in shapely.get_parts(shapely.intersection(world(shapely.LineString([a, b])), box)):
            if l.geom_type == "LineString" and l.length > .01: m.strip(l, "plaza", lo, hi)
    m1, m2 = MID - H1, MID + H1; top = FOOT - T1 * N1; put(shapely.box(m1, 40, m2, top), flat(FLOOR)); main = shapely.box(m1, 40, m2, FOOT)
    for i in range(N1):
        w = top + T1 * i; h = FLOOR - R1 * (i + 1); riser((m2, w), (m1, w), flat(h), flat(h + R1))
        if i < N1 - 1: put(shapely.box(m1, w, m2, w + T1), flat(h))
        for a, b in (((m1, w), (m1, w - T1 if i else 40)), ((m2, w - T1 if i else 40), (m2, w))): riser(a, b, flat(TER - .3), flat(h + R1))
    put(shapely.box(m1, FOOT - T1, m2, FOOT), flat(TER)); put(shapely.difference(shapely.box(A, 40, B, EDGE), main), flat(TER)); low = lambda x, y: walk(x, y) - .3
    for a, b in ((A, MID - H2), (MID + H2, B)): riser((b, EDGE), (a, EDGE), low, flat(TER))
    riser((B, EDGE), (B, 40), lambda x, y: np.full(len(x), 21.), flat(TER)); riser((A, 40), (A, EDGE), lambda x, y: np.full(len(x), 21.), flat(TER))
    for j in range(N2):
        w = EDGE + T2 * j; h = TER - R2 * (j + 1); riser((MID + H2, w), (MID - H2, w), step(h), step(h + R2)); put(shapely.box(MID - H2, w, MID + H2, w + T2), step(h))
    drape(m, shapely.difference(area, world(shapely.union(shapely.box(A, 40, B, EDGE), shapely.box(MID - H2, EDGE - .1, MID + H2, EDGE + T2 * N2)))), "sidewalk", walk, cells, tree)
if __name__ == "__main__":
    from pathlib import Path
    Path("src/library.json").write_text(json.dumps(dict(c=C.tolist(), ang=float(np.arctan2(U[1], U[0])), a=A, b=B, mid=MID, ter=TER, floor=FLOOR, edge=EDGE, foot=FOOT, up=[R1, T1, N1, H1], low=[R2, T2, N2, H2], su=SU, sz=SZ)))
