"""Washington Square Park: what is paved and what is lawn, the sunken fountain basin, and the arch as something people can walk through.
Lawns, beds and the fountain's ring are OpenStreetMap outlines (ODbL); everything else inside the city's park outline is paving. The arch's footprint is the city's building survey.
Frame: x along Washington Square North (east), z towards the fountain. -> src/washington.json"""
import json, numpy as np, shapely
from config import *
ARCH, TILES = 24754, ((-2, -4), (-3, -4), (-2, -5), (-3, -5)); A = np.radians(57.4933 - 90); X = np.array([np.cos(A), np.sin(A)]); ZZ = np.array([np.sin(A), -np.cos(A)]); C = np.array([-965.12, -1910.28]) - ZZ * -.7 * 1 - X * .8
G, HW, HD, OW = 8.5, 8.69, 2.6, 4.57  # ground, half width and depth of the piers' walls (57 ft wide), half the 30 ft opening
F, R = np.array([-1., 54.3]), 11.65; RIM, WET, STEPS, TREAD, RISE = 9.75, 8.66, 4, .55, .3  # basin: middle, outer radius, coping and water level, steps down to the water
world = lambda g: shapely.transform(g, lambda q: C + q[:, :1] * X + q[:, 1:2] * ZZ)
disc = lambda r: world(shapely.Point(*F).buffer(r, quad_segs=18))
KEEP = ("area:landuse=grass", "area:leisure=garden", "area:natural=scrub", "area:natural=shrubbery", "area:landuse=flowerbed", "area:natural=sand"); _r = None
def region():
    """Paving inside the park, basin included."""
    global _r
    if _r is None:
        import gzip; local = lambda g: shapely.transform(g, lambda q: np.column_stack(to_m.transform(q[:, 0], q[:, 1])) - (OX, OY)); to = lambda q: np.column_stack(to_m.transform(*np.asarray(q, "f8")[:, :2].T)) - (OX, OY); c = shapely.Point(*(C + F[1] * ZZ))
        with gzip.open(RAW / "parks.ndjson.gz", "rt", encoding="utf8") as f: P = [local(shapely.from_geojson(json.dumps(g["geometry"]))) for g in map(json.loads, f) if g.get("geometry")]
        park = max((p for p in P if shapely.contains(p, c)), key=lambda p: p.area); L = [shapely.make_valid(shapely.Polygon(to(r[0]), [to(h) for h in r[1:] if len(h) > 3])) for k, t, a in json.loads((RAW / "park_osm.json").read_text()) if k in KEEP for r in a]
        _r = shapely.difference(park, shapely.union_all([g for g in L if shapely.distance(g, c) < 190 and shapely.contains(shapely.box(*park.buffer(5).bounds), g)])).buffer(-.05).buffer(.05); shapely.prepare(_r)
    return _r
piers = lambda e=0.: world(shapely.union_all([shapely.box(-HW - e, -HD - e, -OW + e, HD + e), shapely.box(OW - e, -HD - e, HW + e, HD + e), *[shapely.box(s * 6.63 - 1.4, -HD - 1.5, s * 6.63 + 1.4, -HD) for s in (-1, 1)]]))
opening = lambda: world(shapely.box(-OW, -5, OW, 5))
solid = lambda: shapely.union(piers(.1), disc(R + .1))
def build(m, box, drape, cells, tree, area, up):
    flat = lambda v: (lambda x, y: np.full(len(x), v)); inner = box.buffer(-.01)
    def ring(r0, r1, z):
        for p in shapely.get_parts(shapely.intersection(shapely.difference(disc(r1), disc(r0)) if r0 else disc(r1), box)):
            if p.geom_type == "Polygon" and p.area > .005: m.poly(p, "plaza", flat(z))
    def riser(r, lo, hi, out):
        l = shapely.LineString(shapely.get_coordinates(disc(r))); l = l if out == shapely.is_ccw(shapely.LinearRing(l.coords)) else shapely.reverse(l)
        for q in shapely.get_parts(shapely.intersection(l, inner)):
            if q.geom_type == "LineString" and q.length > .01: m.strip(q, "plaza", lo, flat(hi))
    e = R - .6; ring(e, R, RIM); riser(R, lambda x, y: up(x, y) - .2, RIM, True)
    for i in range(STEPS): h = RIM - RISE * (i + 1); r = e - TREAD * i; riser(r, flat(h), h + RISE, False); ring(r - TREAD, r, h)
    ring(0, e - TREAD * STEPS, RIM - RISE * STEPS - .02); drape(m, shapely.difference(area, disc(R)), "plaza", up, cells, tree)
def arch():
    """The arch as plain blocks, for walking into and clicking: vertices and triangles of two piers and the part above them."""
    V, I = [], []; T = G + 22.4
    def block(x0, x1, z0, z1, y0, y1):
        n = len(V); V.extend([(*(C + x * X + z * ZZ), y) for y in (y0, y1) for x, z in ((x0, z0), (x0, z1), (x1, z1), (x1, z0))]); q = lambda a, b, c, d: I.extend([n + a, n + b, n + c, n + a, n + c, n + d]); q(4, 5, 6, 7); q(3, 2, 1, 0); [q(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]
    for s in (-1, 1): a, b = sorted((s * OW, s * HW)); block(a, b, -HD, HD, 7.2, G + 14.3); block(s * 6.63 - 1.4, s * 6.63 + 1.4, -HD - 1.4, -HD, 7.2, G + 3.3)
    block(-HW, HW, -HD, HD, G + 14.3, T); return np.array(V), np.array(I)
if __name__ == "__main__":
    from pathlib import Path
    Path("src/washington.json").write_text(json.dumps(dict(c=C.tolist(), ang=float(A), g=G, hw=HW, hd=HD, ow=OW, f=F.tolist(), r=R, rim=RIM, wet=WET, steps=STEPS, tread=TREAD, rise=RISE))); r = region(); print("paved", round(r.area), "m2, centre", C.round(2), "arch corners", shapely.get_coordinates(piers()).min(0).round(1), shapely.get_coordinates(piers()).max(0).round(1))
