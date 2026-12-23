"""Everything beyond the detailed tiles: a far version of Manhattan, simplified real massing for the neighbouring
boroughs and New Jersey, and a 4 m ground map with a 32 m terrain grid."""
import json, gzip, struct, time, sys, numpy as np, shapely, mapbox_earcut as earcut, rasterio.features, rasterio.transform, pyarrow.parquet as pq
from PIL import Image
from scipy import ndimage as nd
from config import *
from build_tiles import Z, load
t0 = time.time(); TS = 512; CS = 1024; RAWO = WORK / "raw_far"; RAWO.mkdir(exist_ok=True)
for f in RAWO.glob("*.raw"): f.unlink()
loc = lambda g: shapely.transform(g, lambda c: np.column_stack(to_m.transform(c[:, 0], c[:, 1])) - (OX, OY))
A = json.loads((WORK / "buildings.json").read_text()); by = {a["id"]: i for i, a in enumerate(A)}
man, ctx = {}, []   # Manhattan footprints by index; context (polygon, ground, height)
F = [json.loads(l) for l in gzip.open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8")]; F = [f for f in F if f["geometry"]]
G = loc(shapely.from_geojson([json.dumps(f["geometry"]) for f in F])); big = np.array([max(shapely.get_parts(g), key=lambda p: p.area) if g.geom_type != "Polygon" else g for g in G], object)
for f, g in zip(F, big):
    p = f["properties"]; i = by.get(int(p["doitt_id"]))
    if i is not None: man[i] = g
    elif str(p["bin"])[0] != "1": ctx.append((g, float(p.get("ground_elevation") or 0) * FT, float(p.get("height_roof") or 0) * FT))
nyc = shapely.STRtree(big); T = pq.read_table(RAW / "ov_buildings.parquet", columns=["wkb", "height", "num_floors"]); og = loc(shapely.from_wkb(T["wkb"].to_numpy(zero_copy_only=False))); oh = T["height"].to_numpy(zero_copy_only=False).astype("f8"); of = T["num_floors"].to_numpy(zero_copy_only=False).astype("f8")
c = shapely.centroid(og); cx, cy = shapely.get_x(c), shapely.get_y(c)
# New Jersey side of the state line (mid-Hudson), lon/lat
nj = loc(shapely.Polygon([(-74.2, 40.6), (-74.058, 40.6), (-74.050, 40.66), (-74.0475, 40.687), (-74.0415, 40.701), (-74.026, 40.710), (-74.0185, 40.750), (-74.0085, 40.770), (-73.985, 40.800), (-73.9665, 40.825), (-73.951, 40.850), (-73.933, 40.880), (-73.918, 40.905), (-74.2, 40.905)])); shapely.prepare(nj)
k = np.nonzero(shapely.contains_xy(nj, cx, cy))[0]; hit = np.unique(nyc.query(og[k], predicate="intersects")[0]); k = np.delete(k, hit); est = 0
for i in k:
    g = og[i]; g = g if g.geom_type == "Polygon" else max(shapely.get_parts(g), key=lambda p: p.area); h = oh[i]
    if not h > 0: h = of[i] * 3.3 if of[i] > 0 else 7.5; est += 1
    ctx.append((g, None, float(h)))
print("context candidates", len(ctx), "of which NJ", len(k), "NJ without a recorded height", est, round(time.time() - t0, 1), flush=True)
# ---------- meshes ----------
def prism(p, z0, z1, idv, V, N, U, I, n):
    r = np.asarray(shapely.geometry.polygon.orient(p).exterior.coords)[:-1, :2]; m = len(r); q = np.roll(r, -1, 0); d = q - r; L = np.hypot(*d.T); ok = L > .05; r, q, d, L = r[ok], q[ok], d[ok], L[ok]; m = len(r)
    if m < 3: return n
    nn = np.column_stack([d[:, 1], -d[:, 0]]) / L[:, None]; v = np.empty((m * 4 + m, 3)); v[:4 * m:4, :2] = r; v[1:4 * m:4, :2] = q; v[2:4 * m:4, :2] = q; v[3:4 * m:4, :2] = r; v[:4 * m:4, 2] = v[1:4 * m:4, 2] = z0; v[2:4 * m:4, 2] = v[3:4 * m:4, 2] = z1; v[4 * m:, :2] = r; v[4 * m:, 2] = z1
    no = np.zeros((5 * m, 3)); no[:4 * m, :2] = np.repeat(nn, 4, 0); no[4 * m:, 2] = 1; u = np.zeros((5 * m, 4)); u[1:4 * m:4, 0] = u[2:4 * m:4, 0] = L; u[:4 * m, 1] = np.repeat(L, 4); u[4 * m:, 1] = 0; u[:, 2] = z1; u[:, 3] = idv[1]
    b = np.arange(m) * 4; t = earcut.triangulate_float64(r, np.array([m], np.uint32)).reshape(-1, 3)
    V.append(np.column_stack([v, np.full(5 * m, idv[0])])); N.append(no); U.append(u); I.append(np.concatenate([np.column_stack([b, b + 1, b + 2]), np.column_stack([b, b + 2, b + 3]), t + 4 * m]) + n); return n + 5 * m
def write(name, i, j, S, sc, V, N, U, I):
    V, N, U, I = map(np.concatenate, (V, N, U, I)); x0, y0 = (i + .5) * S, (j + .5) * S
    pos = np.column_stack([(V[:, 0] - x0) * sc, (V[:, 2] - 256) * sc, -(V[:, 1] - y0) * sc, V[:, 3]]); out = dict(bpos=np.clip(np.round(pos), -32767, 32767).astype("<i2"), bnor=np.round(np.column_stack([N[:, 0], N[:, 2], -N[:, 1], np.zeros(len(N))]) * 127).astype("i1"), buv=np.clip(np.round(np.column_stack([U[:, 0], U[:, 1], U[:, 2] + 32, U[:, 3] + 32]) * 64), 0, 65535).astype("<u2"), bidx=I.astype("<u4").ravel())
    meta = dict(i=i, j=j, far=name, c=[x0, -y0], top=float(V[:, 2].max()), a={k: [str(a.dtype), a.shape[1] if a.ndim > 1 else 1, len(a)] for k, a in out.items()}, graph=[]); b = json.dumps(meta).encode(); b += b" " * (-len(b) % 4)
    with open(RAWO / f"{name}_{i}_{j}.raw", "wb") as f:
        f.write(struct.pack("<I", len(b))); f.write(b)
        for a in out.values(): r = a.tobytes(); f.write(r + b"\0" * (-len(r) % 4))
    return len(I)
def simp(g, tol):
    s = g.simplify(tol); s = s if s.geom_type == "Polygon" and s.is_valid and s.area > .5 * g.area else g; return shapely.Polygon(s.exterior)
z = np.load(WORK / "buildings.npz"); BV, BN, BD, BI, vo, io = (z[k] for k in ("V", "N", "D", "I", "vo", "io")); tiles = {}
for i, a in enumerate(A): tiles.setdefault((int(a["x"] // TS), int(a["n"] // TS)), []).append(i)
tot = 0; full = 0
for (ti, tj), L in tiles.items():
    V, N, U, I = [], [], [], []; n = 0
    for b in L:
        a = A[b]; s = slice(vo[b], vo[b + 1]); idv = (b - 32767, -32.)
        if a["h"] > 95 or b not in man:                                  # towers keep their real surveyed shape
            v = BV[s]; d = BD[s]; V.append(np.column_stack([v, np.full(len(v), idv[0])])); N.append(BN[s]); U.append(np.maximum(d, [0, 0, -32, -32])); I.append(BI[io[b]:io[b + 1]].reshape(-1, 3).astype("i8") + n); n += len(v); full += 1; continue
        g = simp(man[b], 1.2); base = a["base"] - 1; v = BV[s]; t = BI[io[b]:io[b + 1]].reshape(-1, 3); r = t[BN[s][t[:, 0], 2] > .3]; zt = v[r][:, :, 2].mean(1); e1 = v[r[:, 1], :2] - v[r[:, 0], :2]; e2 = v[r[:, 2], :2] - v[r[:, 0], :2]; ar = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
        if not len(r): n = prism(g, base, a["top"], idv, V, N, U, I, n); continue
        o = np.argsort(zt); cs = np.cumsum(ar[o]) / ar.sum(); zz = zt[o]
        if a["h"] < 28 or zz[-1] - zz[0] < 6: n = prism(g, base, float(zz[np.searchsorted(cs, .5)]), idv, V, N, U, I, n); continue
        lv = sorted({round(float(zz[min(len(zz) - 1, np.searchsorted(cs, q))]), 0) for q in (.12, .4, .75, .97)}); prev = base; P = shapely.polygons(v[r][:, :, :2])
        for q in lv:                                                     # tiers from the surveyed roof levels
            if q - prev < 3: continue
            m = zt >= q - 1.5
            if not m.any(): break
            w = shapely.unary_union(shapely.buffer(P[m], .05)).buffer(1.5, join_style="mitre").buffer(-1.5, join_style="mitre")
            for p in shapely.get_parts(w):
                if p.area > 20: n = prism(simp(p, 1.0), prev - (.5 if prev > base else 0), q, idv, V, N, U, I, n)
            prev = q
    if V: tot += write("m", ti, tj, TS, 64, V, N, U, I)
print("far Manhattan tris", tot, "full-shape towers", full, round(time.time() - t0, 1), flush=True)
hull = shapely.unary_union([shapely.box(i * TS, j * TS, (i + 1) * TS, (j + 1) * TS) for i, j in tiles]); shapely.prepare(hull); rng = np.random.default_rng(3); cells = {}; used = 0
cg = np.array([c[0] for c in ctx], object); ds = shapely.distance(shapely.centroid(cg), hull); ar = shapely.area(cg)
for q, (g, e, h) in enumerate(ctx):
    d = ds[q]
    if h < 2.5 or ar[q] < (40 if d < 900 else 75 if d < 2200 else 140) or (d > 4500 and h < 9 and ar[q] < 500) or (d > 7000 and h < 16 and ar[q] < 1500): continue
    x, y = g.representative_point().coords[0]; e = float(Z(np.array([x]), np.array([y]))[0]) if e is None else e
    if h < 26 and ar[q] < 700: r = shapely.minimum_rotated_rectangle(g); p = r if ar[q] / max(r.area, 1) > .72 else simp(g, 1.5)
    else: p = simp(g, 1.2)
    C = cells.setdefault((int(x // CS), int(y // CS)), [[], [], [], [], 0]); C[4] = prism(p, e - 1.5, e + h, (int(rng.integers(0, 32000)), e), *C[:4], C[4]); used += 1
tc = sum(write("c", i, j, CS, 32, *C[:4]) for (i, j), C in cells.items() if C[4]); print("context buildings", used, "tris", tc, "cells", len(cells), round(time.time() - t0, 1), flush=True)
# ---------- ground map ----------
D = np.load(WORK / "dem.npy", mmap_mode="r"); m = json.loads((WORK / "dem.json").read_text()); d4 = np.nan_to_num(np.asarray(D[::2, ::2], "f4")); H, W = d4.shape; tr = rasterio.transform.from_origin(m["x0"], m["y1"], 4, 4)
ras = lambda gs: rasterio.features.rasterize(((g, 1) for g in gs if g is not None and not g.is_empty), (H, W), transform=tr, dtype="u1").astype(bool)
g, P = load("hydro"); fc = np.array([p["feat_code"] for p in P]); water = ras(g[np.isin(fc, ["2620", "2660"])]); lake = ras(g[~np.isin(fc, ["2620", "2660", "2650"])])
g, P = load("hydrostruct"); pier = ras(g[np.array([p["feat_code"] == "2800" for p in P])]); njm = ras([nj]); low = nd.binary_opening(((d4 < .55) & njm) | (d4 < .05), iterations=2); lb, k = nd.label(low); sz = np.bincount(lb.ravel()); sz[0] = 0; water |= (sz > 4000)[lb]
# the lidar terrain is hydro-flattened: water surfaces have exactly constant height, land never does
flat = (nd.maximum_filter(d4, 5) - nd.minimum_filter(d4, 5) < .004) & (d4 < 1.4); lz, k = nd.label(flat); sz = np.bincount(lz.ravel()); sz[0] = 0; water |= nd.binary_dilation((sz > 60)[lz], iterations=2) & (d4 < 1.4)
# New Jersey's half of the river: the lidar spans open water with stretched triangles that look like sandbars, so shoreline and piers come from OpenStreetMap (pipeline/water_osm.py); land lies left of a coastline way
WO = json.loads((RAW / "water_osm.json").read_text()); bx = shapely.box(m["x0"], m["y1"] - H * 4, m["x0"] + W * 4, m["y1"]); sl = [shapely.LineString(o["p"]) for o in WO if o["kind"] == "shore" and shapely.LineString(o["p"]).intersects(bx)]
cellsW = list(shapely.get_parts(shapely.polygonize([shapely.node(shapely.union_all([*(shapely.intersection(l, bx) for l in sl), bx.exterior]))]))); vote = np.zeros(len(cellsW)); tw = shapely.STRtree(cellsW)
for l in sl:
    q = shapely.get_coordinates(l); d = q[1:] - q[:-1]; h = np.hypot(*d.T); j = h > 2; c = (q[1:] + q[:-1])[j] / 2; nl = np.column_stack([-d[j, 1], d[j, 0]]) / h[j, None]
    for sg in (1, -1): ii, jj = tw.query(shapely.points(c + nl * sg * .5), predicate="within"); np.add.at(vote, jj, sg)
sea0 = ras([c for c, v in zip(cellsW, vote) if v < 0]); water |= nd.binary_erosion(sea0, iterations=4); sea = sea0 & njm;  # the city's outline ends at the state line, a little east of the line used here
close = nd.distance_transform_edt(~sea) < 150
jp = ras([shapely.make_valid(shapely.Polygon(o["p"])) if o["closed"] and len(o["p"]) > 3 else shapely.LineString(o["p"]).buffer(2.2) for o in WO if o["kind"] == "pier" and not o["floating"]]) & njm
water = np.where(njm & close, sea & ~jp, water); print("New Jersey water from the map, km2", round(float((sea & ~jp).sum()) * 16e-6, 2), flush=True)
water &= ~pier
g, P = load("roadbed"); road = ras(g); g, P = load("parks"); sc = np.array([p["sub_code"] for p in P]); park = ras(g[np.isin(sc, ["498000", "498500", "495000"])]); roof = ras(list(cg) + list(man.values()))
rg = np.random.default_rng(1); n1 = nd.gaussian_filter(rg.standard_normal((H, W)).astype("f4"), 1.2); n1 /= n1.std(); n2 = nd.gaussian_filter(rg.standard_normal((H // 8 + 1, W // 8 + 1)).astype("f4"), 3); n2 = np.kron(n2 / n2.std(), np.ones((8, 8), "f4"))[:H, :W]
tq = [json.loads(l)["location"]["coordinates"] for l in gzip.open(RAW / "treepoints.ndjson.gz", "rt", encoding="utf8")]; tx, ty = to_m.transform(*np.array(tq).T); r_, c_ = ((m["y1"] - (ty - OY)) / 4).astype(int), ((tx - OX - m["x0"]) / 4).astype(int); ok = (r_ >= 0) & (r_ < H) & (c_ >= 0) & (c_ < W); tree = np.zeros((H, W), "f4"); np.add.at(tree, (r_[ok], c_[ok]), 1); tree = np.clip(nd.gaussian_filter(tree, 1) * 5, 0, 1)[..., None]
im = np.empty((H, W, 3), "f4"); im[:] = (118, 114, 106); im[njm & ~roof] = (104, 110, 90)
for mask, col in ((roof, (128, 125, 120)), (road, (84, 84, 87)), (park, (92, 108, 62)), (lake & ~water, (52, 66, 62))): im[mask] = col
im = im * (1 - tree * .62) + np.array((52, 70, 34)) * tree * .62; im *= (1 + .07 * n1 + .05 * n2)[..., None]; land = ~water
idx = nd.distance_transform_edt(water, return_distances=False, return_indices=True); near = nd.binary_dilation(land, iterations=6); im[near & water] = im[idx[0], idx[1]][near & water]; im[~near] = 90
Image.fromarray(np.dstack([np.clip(im, 0, 255).astype("u1"), (land * 255).astype("u1")]), "RGBA").save(OUT / "ctx.webp", quality=80, method=4)
s = 8; h32 = np.where(land, d4, d4[idx[0], idx[1]]); hh = nd.uniform_filter(h32, 5)[::s, ::s]; lm = nd.maximum_filter(land, 17)[::s, ::s]; (OUT / "ctx_h.bin").write_bytes(gzip.compress(np.round(hh * 50).astype("<i2").tobytes())); (OUT / "ctx_l.bin").write_bytes(gzip.compress(lm.astype("u1").tobytes()))
(OUT / "ctx.json").write_text(json.dumps(dict(x0=m["x0"], z0=-m["y1"], w=W * 4, h=H * 4, gw=hh.shape[1], gh=hh.shape[0], step=32))); # coarse real coastline outside the mapped area, 250 m px, +-64 km
nl = json.loads((RAW / "ne_10m_land.geojson").read_text(encoding="utf8")); lg = shapely.intersection(shapely.make_valid(shapely.from_geojson([json.dumps(f["geometry"]) for f in nl["features"]])), shapely.box(-75.4, 39.6, -72.4, 41.7)); lg = loc(shapely.segmentize(lg[~shapely.is_empty(lg)], .05))
Image.fromarray(rasterio.features.rasterize(((q, 255) for q in lg), (512, 512), transform=rasterio.transform.from_origin(-64000, 64000, 250, 250), dtype="u1")).save(OUT / "coast.png")
print("ground map", W, H, "land %", round(land.mean() * 100, 1), round(time.time() - t0, 1))
