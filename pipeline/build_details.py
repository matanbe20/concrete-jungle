"""Things that stand out from walls and lawns -> data/work/details.npy, rows [kind, x, n, z, ry, sx, sy, sz, seed].
Buildings: cornices, fire escapes, awnings, entrance canopies, stoops and window air-conditioners. Their walls, floors and window bays are the real ones used by the facade shader; which walls carry them is a rule by age, height and use.
Parks and streets: benches, lamps, baskets, tables, hydrants, bollards, fences, hedges, walls, shrubs and flagpoles stand where OpenStreetMap maps them."""
import json, pickle, sys, numpy as np, shapely
from shapely import STRtree
from config import *
from build_tiles import Z as dem, local
KIND = {k: i for i, k in enumerate("cornice escape ac awning canopy stoop bench plamp basket table hydrant bollard fence hedge wall shrub flag flower railb railh string pile lampb lamph rstoop rdoor rwin rlint rbay rbaya bed tdoor tdoorg portal".split())}
rng = np.random.default_rng(11); OUTR = []
def put(k, x, n, z, ry, sx=1, sy=1, sz=1, seed=None):
    x = np.atleast_1d(np.asarray(x, "f8")); m = len(x); f = lambda v: np.broadcast_to(np.asarray(v, "f8"), m)
    OUTR.append(np.column_stack([np.full(m, KIND[k]), x, f(n), f(z), f(ry), f(sx), f(sy), f(sz), rng.random(m) if seed is None else f(seed)]))
def thash(v): # three.js hash()
    s = (np.asarray(v, "f8").astype("u8") * 747796405 + 2891336453) & 0xffffffff; w = (((s >> ((s >> 28) + 4)) ^ s) * 277803737) & 0xffffffff; return (((w >> 22) ^ w) & 0xffffffff) / 2 ** 32
S = pickle.load(open(WORK / "tiles_state.pkl", "rb"))
BAY = np.array([1.85, 2.25, 2.55, 2.10, 1.55, 3.40, 2.45, 2.90, 3.60, 3.60, 4.75, 2.55, 2.45]); SILL = np.array([.20, .24, .24, .16, .05, .27, .22, .07, .20, .18, .165, .16, .22])

def buildings(then=None):
    q = np.load(WORK / "buildings.npz"); V, N, D, vo, Ix, io = q["V"], q["N"], q["D"], q["vo"], q["I"], q["io"]; A = json.loads((WORK / "buildings.json").read_text()); T = np.fromfile(OUT / "buildings.bin", "<f4").reshape(-1, 12); assert len(T) == len(A)
    b = np.repeat(np.arange(len(A)), np.diff(vo)); w = (np.abs(N[:, 2]) < .3) & (D[:, 1] > 2.2); v, n, d, b = V[w].astype("f8"), N[w].astype("f8"), D[w].astype("f8"), b[w]; n = n[:, :2] / np.linalg.norm(n[:, :2], axis=1)[:, None]; t = np.column_stack([-n[:, 1], n[:, 0]]); o = v[:, :2] - t * d[:, :1]
    key = np.column_stack([b, np.round(o * 2), np.round(n * 20), np.round(d[:, 1] * 4), np.round(d[:, 2] * 2)]).astype("i8"); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); zmin = np.full(len(first), 1e9); np.minimum.at(zmin, inv, v[:, 2])
    b, o, n, t, W, wt, bl = b[first], o[first], n[first], t[first], d[first, 1], d[first, 2], d[first, 3]; tb = T[b]; g, fl, st, yr, seed, ret, use, H = tb[:, 0], np.maximum(tb[:, 2], 1), tb[:, 3].astype(int), tb[:, 4], tb[:, 5].astype("f8"), tb[:, 6], tb[:, 7], tb[:, 10]
    ST = STRtree(np.concatenate([S["sidewalk"][1], S["road"][1]])); street = np.zeros(len(b), bool)
    for off in (1.5, 4.5): 
        for f in (.35, .65): p = o + t * (W * f)[:, None] + n * off; street[np.unique(ST.query(shapely.points(p), predicate="within")[0])] = True
    vis = wt - np.maximum(bl, g); ok = street & (vis > 3) & (zmin < g + 6) & (T[b, 9] == T[b, 9]); b, o, n, t, W, wt, bl, g, fl, st, yr, seed, ret, use, H = (x[ok] for x in (b, o, n, t, W, wt, bl, g, fl, st, yr, seed, ret, use, H)); m = len(b); ry = np.arctan2(n[:, 0], -n[:, 1]); print("street walls", m, "on", len(np.unique(b)), "buildings")
    h1 = np.where((ret > .5) & (st != 0), np.clip(H / fl * 1.22, 3.6, 6.5), H / fl); row = (st == 0) & (ret < .5) & (H > 7.5); lev = np.maximum(np.round((H - 2.35) / 3.45), 1); fl = np.where(row, lev + 1, fl); h1 = np.where(row, 2.35, h1); fh = np.where(fl > 1.5, (H - h1) / np.maximum(fl - 1, 1), H); bw0 = BAY[st] * (.9 + .22 * thash(np.float32(seed) * np.float32(57.1))); k = np.maximum(np.floor(W / bw0 + .35), 1); bw = W / k; masonry = np.isin(st, [0, 1, 2, 6, 8]); r = np.random.default_rng(3).random((m, 8)); modelled = np.isin(b, [256, 1269, 25951, 27198, 44073, 44620])
    # wall outlines can be stepped: an item is kept only where the wall's own triangles cover its spot
    gid = np.full(len(D), -1); gid[np.nonzero(w)[0]] = inv; new = np.full(len(ok), -1); new[ok] = np.arange(ok.sum()); tri = (Ix.astype("i8") + np.repeat(vo[:-1], np.diff(io))).reshape(-1, 3); tg = gid[tri]; tri = tri[(tg[:, 0] >= 0) & (tg == tg[:, :1]).all(1)]; k3 = new[gid[tri[:, 0]]]; tri, k3 = tri[k3 >= 0], k3[k3 >= 0]
    ring = np.stack([D[tri, 0] + k3[:, None] * 400.0, V[tri, 2].astype("f8")], -1); FACE = STRtree(shapely.polygons(np.concatenate([ring, ring[:, :1]], 1)))
    def on(i, u, z): h = np.zeros(len(i), bool); h[np.unique(FACE.query(shapely.points(np.asarray(u, "f8") + np.asarray(i) * 400.0, np.asarray(z, "f8")), predicate="intersects")[0])] = True; return h
    P = lambda i, u, out=0: o[i] + t[i] * np.asarray(u)[:, None] + n[i] * np.asarray(out).reshape(-1, 1)
    drop = []
    # cornices: bracketed sections of about 2.4 m along the top of older street walls
    i = np.nonzero(masonry & (yr < 1945) & (H < 75) & (W > 3) & ~modelled & (wt > g + H * .8))[0]; c = np.maximum(np.round(W[i] / 2.4), 1).astype(int); j = np.repeat(i, c); u = np.concatenate([(np.arange(q) + .5) / q for q in c]) * W[j]; c2 = W[j] / np.repeat(c, c); f = on(j, u, wt[j] - .25); drop.append(int((~f).sum())); j, u, c2 = j[f], u[f], c2[f]; p = P(j, u); put("cornice", p[:, 0], p[:, 1], wt[j] - 1.05, ry[j], c2, np.where(H[j] > 30, 1.35, 1), np.where(H[j] > 30, 1.3, 1), seed[j])
    # fire escapes: walk-ups of four to seven storeys from before 1938
    i = np.nonzero(np.isin(st, [1, 2, 8]) & (yr < 1938) & (yr > 1860) & (fl >= 4) & (fl <= 7) & (use < 2.5) & (W > 5.2) & (W < 60) & (r[:, 0] < .80) & ~modelled)[0]
    for a in i:
        cols = max(1, int(round(W[a] / 11))); hid = (max(bl[a], g[a]) - g[a])
        for q in range(cols):
            bay = np.clip(np.round((q + .5) / cols * k[a]), 1, max(k[a] - 1, 1)); u = bay * bw[a] if k[a] > 1 else W[a] / 2; s = np.arange(1, int(fl[a])); s = s[g[a] + h1[a] + (s - 1) * fh[a] > max(bl[a], g[a]) + .5]
            if len(s): s = s[on(np.full(len(s), a), np.full(len(s), u), g[a] + h1[a] + (s - 1) * fh[a] + SILL[st[a]] * fh[a] + 1)]
            if len(s): e = P(np.full(len(s), a), np.full(len(s), u)); put("escape", e[:, 0], e[:, 1], g[a] + h1[a] + (s - 1) * fh[a] + SILL[st[a]] * fh[a] - .25, ry[a] , min(2 * bw[a] * .96, 4.4), fh[a], np.where(s == s.max(), 2, 1) if len(s) > 1 else 1, r[a, 1])
    # window air-conditioners in homes
    AC = []
    i = np.nonzero(np.isin(st, [0, 1, 2, 5, 8]) & (use < 1.5) & (yr < 1985) & (fl >= 3) & ~modelled)[0]
    for a in i:
        s = np.arange(3 if row[a] else 1, int(min(fl[a], 22))); K = int(k[a]); m_ = rng.random((len(s), K)) < .05 + .17 * r[a, 2]; y, x = np.nonzero(m_); z = g[a] + h1[a] + y * fh[a] + SILL[st[a]] * fh[a]; ok = (z > bl[a] + .3) & (z < wt[a] - 2) & ((y >= 2) | ~row[a])
        if ok.any(): AC.append(np.column_stack([np.full(ok.sum(), a), (x[ok] + .5) * bw[a], z[ok]]))
    AC = np.concatenate(AC); a = AC[:, 0].astype(int); f = on(a, AC[:, 1], AC[:, 2] + .5); drop.append(int((~f).sum())); a, AC = a[f], AC[f]; e = P(a, AC[:, 1]); put("ac", e[:, 0], e[:, 1], AC[:, 2], ry[a]); print("dropped where the wall is lower: cornices, air-conditioners", drop)
    # shop awnings, one shop is three bays wide as on the signs
    i = np.nonzero((ret > .5) & (st != 0) & ~np.isin(st, [4, 7]) & (fl < 16) & (bl < g + 2) & ~modelled)[0]
    for a in i:
        L = int(k[a] // 3)
        for q in range(max(L, 1)):
            if rng.random() < .42: w = min(3, k[a]) * bw[a]; e = P(np.array([a]), np.array([(q + .5) * w])); put("awning", e[:, 0], e[:, 1], g[a] + h1[a] * .79, ry[a], w * .94, 1, .8 + .5 * rng.random())
    # entrance canopies of larger apartment houses, stoops of row houses: widest street wall of each building
    big = np.zeros(m, bool); od = np.lexsort((-W, b)); fb = np.concatenate([[True], b[od][1:] != b[od][:-1]]); big[od[fb]] = True
    # street doors: tenements in an end bay beside the shop or in the middle, prewar blocks as near the middle as the wall allows, under the canopy. The stone matches the wall shader (tc there)
    tc = thash(np.float32(seed) * np.float32(318.7)); shop = ret > .5; f = ~modelled & (bl < g + 2) & (H > 7) & (h1 > 2.7)
    def door_at(i, half, ends): # one place per building: a stepped front is many wall pieces, and the widest need not reach the ground. Every bay of each piece is tried, wide pieces first
        n_ = np.minimum(k[i], 40).astype(int); a = np.repeat(i, n_); c = np.concatenate([np.arange(q) for q in n_]); c = c + np.maximum(k[a] - 40, 0) // 2; u = (c + .5) * bw[a]; last = (r[a, 5] < .5) & ((k[a] - 1) % 3 != 1); want = np.where(ends & shop[a], np.where(last, k[a] - 1, 0), k[a] // 2); q = (u > half - .1) & (u < W[a] - half + .1); a, c, u, want = a[q], c[q], u[q], want[q]
        q = on(a, u - half * .85, g[a] + 1.6) & on(a, u + half * .85, g[a] + 1.6); a, c, u, want = a[q], c[q], u[q], want[q]; o_ = np.lexsort((np.abs(c - want), -np.round(W[a], 1), b[a])); a, u = a[o_], u[o_]; q = np.r_[True, b[a][1:] != b[a][:-1]]; return a[q], u[q]
    pi, pu = door_at(np.nonzero(f & (st == 2) & (W > 8))[0], 1.8, False); e = P(pi, pu); z = dem(*(e + n[pi] * .8).T) + .15; put("portal", e[:, 0], e[:, 1], z, ry[pi], 1, np.clip((g[pi] + h1[pi] * np.where(shop[pi], .98, 1.02) - z) / 4, .72, 1.25), 1, tc[pi])
    i, u = door_at(np.nonzero(f & (W > 3.6) & (k >= np.where(shop, 2, 1)) & ((st == 1) | (st == 2) & ~np.isin(b, b[pi])))[0], .9, True); e = P(i, u); z = dem(*(e + n[i] * .8).T) + .15; sc = np.clip(bw[i] / 2.25, .8, 1.12); tone = np.where(st[i] == 2, .6, tc[i])
    for m_, o_ in ((r[i, 6] < .5, "tdoor"), (r[i, 6] >= .5, "tdoorg")): put(o_, e[m_, 0], e[m_, 1], z[m_], ry[i[m_]], sc[m_], np.clip((g[i] + h1[i] * .79 - np.where(shop[i], .34, 0) - z) / 3.3, .74, 1.1)[m_], 1, tone[m_])
    print("street doors: portals", len(pi), "house doors", len(i), "tenements without", len(np.setdiff1d(b[st == 1], b[i])), "prewar without", len(np.setdiff1d(b[st == 2], np.r_[b[i], b[pi]])))
    # entrance canopies of larger apartment houses, over the portal where there is one
    ci = np.concatenate([pi, np.nonzero(big & np.isin(st, [5, 1, 8]))[0]]); cu = np.concatenate([pu, ((k // 2 + .5) * bw)[ci[len(pi):]]]); q = (use[ci] < 1.5) & (fl[ci] >= 9) & (W[ci] > 12) & (r[ci, 3] < .55) & (bl[ci] < g[ci] + 2); i, u = ci[q], cu[q]; e = P(i, u); put("canopy", e[:, 0], e[:, 1], dem(*(e + n[i] * 1.5).T) + .15, ry[i], 1, 1, 1, r[i, 4])
    # rowhouses (the street wall of each): the parlour floor lies 2.35 m up, reached by a stoop as long as the pavement allows; where it is too narrow the door is at street level
    i = np.nonzero(big & row & (W > 3.6) & (W < 13) & (bl < g + 2) & (yr < 1925))[0]; K = k[i]; left = r[i, 5] < .85; half_ = np.minimum(1.06 * np.clip(bw[i] / 1.85, .85, 1.12), W[i] / 2); du = np.where(left, np.maximum(.5 * bw[i], half_), W[i] - np.maximum(.5 * bw[i], half_)); e = P(i, du); f = on(i, du, g[i] + 3.6); i, K, left, du, e = i[f], K[f], left[f], du[f], e[f]
    RT = STRtree(S["road"][1]); room = np.full(len(i), 9.0)
    for q in np.arange(9, .4, -.25): room[np.unique(RT.query(shapely.points(e + n[i] * q), predicate="within")[0])] = q
    zs = dem(*(e + n[i] * 1.8).T) + .15; rise = g[i] + 2.35 - zs; proj = np.clip(room - 1.9, 0, 4.1); tall = (proj > 2.4) & (rise > 1.3) & (rise < 3.4); sx, sy = bw[i] / 1.85, fh[i] / 3.45; j = i[tall]; w = np.clip(sx[tall], .85, 1.12)
    put("rstoop", e[tall, 0], e[tall, 1], zs[tall], ry[j], w, rise[tall] / 2.35, proj[tall] / 3.7, seed[j]); put("rdoor", e[tall, 0], e[tall, 1], g[j] + 2.35, ry[j], w, np.minimum(sy[tall], 1.08), 1, seed[j]); low = ~tall; put("rdoor", e[low, 0], e[low, 1], zs[low], ry[i[low]], np.clip(sx[low], .8, 1) * .9, .66, .8, seed[i[low]])
    arched = r[i, 6] < .5; kind = np.where((K >= 3) & (lev[i] >= 2) & (bw[i] * 2 < W[i] + .1), np.where(r[i, 7] < .30, 1, np.where(r[i, 7] < .50, 2, 0)), 0); mid = np.where(K >= 3, np.where(left, 2, K - 2), 1) * bw[i]; z1 = g[i] + 2.35 + fh[i]; ok = on(i, mid - 1, z1 + 2.4) & on(i, mid + 1, z1 + 2.4) & (z1 + fh[i] * 1.1 < wt[i] - .8); kind[~ok] = 0
    for q, o_ in ((1, "rbay"), (2, "rbaya")): f = kind == q; e2 = P(i[f], mid[f]); put(o_, e2[:, 0], e2[:, 1], z1[f] + .12, ry[i[f]], np.minimum(2 * bw[i[f]], 3.6) / 2.85, sy[f], np.where(room[f] < 3.5, .7, 1), seed[i[f]])
    for s_ in (0, 1):
        a = np.repeat(np.arange(len(i)), K.astype(int)); c = np.concatenate([np.arange(int(q)) for q in K]); door = c == np.where(left, 0, K - 1)[a]; u = (c + .5) * bw[i[a]]; z0 = g[i[a]] + 2.35 + s_ * fh[i[a]]
        under = (kind[a] > 0) & (np.abs(u - mid[a]) < bw[i[a]] * 1.1); keep = (~door | ~tall[a]) & (arched[a] | ~under) if s_ == 0 else ~under; keep &= on(i[a], u, z0 + 2.6); a, u, z0 = a[keep], u[keep], z0[keep]; e2 = P(i[a], u); f = arched[a] & (s_ == 0)
        for m_, o_ in ((f, "rwin"), (~f, "rlint")): put(o_, e2[m_, 0], e2[m_, 1], z0[m_], ry[i[a[m_]]], sx[a[m_]], sy[a[m_]], 1, seed[i[a[m_]]])
    # railed areas before the basement, some planted; what people have to walk round
    da = np.minimum(proj * .42, 1.5); ends = np.where(left, W[i], 0.0); near_ = du + np.where(left, 1, -1) * 1.02 * np.clip(sx, .85, 1.12); L_ = np.abs(ends - near_); f = tall & (L_ > .8); q = i[f]; c = P(q, (ends + near_)[f] / 2, da[f]); zz = dem(c[:, 0], c[:, 1]) + .12; put("fence", c[:, 0], c[:, 1], zz, ry[q], L_[f], .95, 1); c2 = P(q, np.clip(ends[f], .05, W[q] - .05), da[f] / 2); put("fence", c2[:, 0], c2[:, 1], zz, ry[q] + np.pi / 2, da[f], .95, 1)
    h = r[q, 1] < .45; c3 = P(q, (ends + near_)[f] / 2, da[f] * .62); put("hedge", c3[h, 0], c3[h, 1], zz[h], ry[q[h]], L_[f][h] * .75, .55 + .3 * r[q[h], 2], .45)
    t_, n_ = t[j], n[j]; a = P(j, du[tall] - 1.04 * w); b_ = P(j, du[tall] + 1.04 * w); out = n_ * (proj[tall] + .25)[:, None]; np.save(WORK / "stoops.npy", np.stack([a, b_, b_ + out, a + out], 1)); print("rowhouses", len(i), "with stoop", len(j), "stoop length m", np.percentile(proj[tall], [5, 50, 95]).round(1), "rise", np.percentile(rise[tall], [5, 50, 95]).round(2), "bays", int((kind > 0).sum()))
    # planted beds round the street trees before them
    TQ = S["trees"]; N_ = STRtree(shapely.points(e)); q, dist = N_.query_nearest(shapely.points(TQ[:, :2]), max_distance=9, return_distance=True, all_matches=False); f = r[i[q[1]], 3] < .62; tq, hq = q[0][f], i[q[1][f]]; c = TQ[tq, :2]; put("bed", c[:, 0], c[:, 1], dem(c[:, 0], c[:, 1]) + .13, ry[hq] + np.pi, 1, 1, 1); print("tree beds", len(tq))
    if then: then(locals())

import washington, wtc, hudson, bethesda, belvedere; FOUNTAIN = shapely.union(washington.disc(washington.R + 1), wtc.region().buffer(8))  # modelled by hand
def parks():
    P = json.loads((RAW / "park_osm.json").read_text()); by = {}
    for k, t, g in P: by.setdefault(k, []).append((t, g))
    pts = {k: [(t, g if not isinstance(g[0], list) else list(np.mean(g, 0))) for t, g in v] for k, v in by.items() if not k.startswith(("area", "barrier=fence", "barrier=hedge", "barrier=wall", "barrier=ret"))}
    xy = lambda L: np.column_stack(to_m.transform(*np.asarray(L, "f8").reshape(-1, 2).T)) - (OX, OY)
    foot = STRtree(local(shapely.from_geojson([json.dumps(json.loads(l)["geometry"]) for l in __import__("gzip").open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8") if json.loads(l)["geometry"]])))
    def free(p, r=0): h = np.unique(foot.query(shapely.points(p), predicate="within")[0]); m = np.ones(len(p), bool); m[h] = False; return m & (dem(p[:, 0], p[:, 1]) > .3)
    WT, WG = S["water"]; dry = lambda p: ~np.isin(np.arange(len(p)), WT.query(shapely.points(p), predicate="within")[0]); free0 = free; free = lambda p: free0(p) & (dry(p) | hudson.dry(p))
    PT, PG = S["path"]; grass = S["grass"][0]; z = lambda p: dem(p[:, 0], p[:, 1]) + .15
    by = {**by, **pts}; p = xy([g for _, g in by["amenity=bench"]]); dr = np.array([float(t["direction"]) if str(t.get("direction", "")).replace(".", "").isdigit() else np.nan for t, _ in by["amenity=bench"]]); f = free(p); p, dr = p[f], dr[f]
    near = PT.nearest(shapely.points(p)); c = shapely.get_coordinates(shapely.line_interpolate_point(shapely.boundary(PG[near]), shapely.line_locate_point(shapely.boundary(PG[near]), shapely.points(p)))); ins = shapely.contains_xy(PG[near], p); d = (c - p) * np.where(ins, -1, 1)[:, None]; far = np.hypot(*(c - p).T) > 9
    # a bench off the path faces it; one on the path faces across it, away from the nearer edge
    ry = np.where(~np.isnan(dr), np.radians(180 - dr), np.where(far, (p[:, 0] * 7.3) % 6.28, np.arctan2(d[:, 0], -d[:, 1]))); put("bench", p[:, 0], p[:, 1], z(p), ry)
    p = xy([g for _, g in by["highway=street_lamp"]]); inp = np.zeros(len(p), bool); inp[np.unique(grass.query(shapely.points(p), predicate="within")[0])] = True; p = p[inp & ~hudson.inregion(p) & free(p) & ~shapely.contains_xy(wtc.SITE, p[:, 0], p[:, 1])]; p = np.vstack([p, bethesda.lamps(), belvedere.lamps()]); put("plamp", p[:, 0], p[:, 1], z(p), 0); print("park lamps", len(p))
    for k, o in (("amenity=waste_basket", "basket"), ("leisure=picnic_table", "table"), ("emergency=fire_hydrant", "hydrant"), ("barrier=bollard", "bollard"), ("natural=shrub", "shrub"), ("man_made=flagpole", "flag")): p = xy([g for _, g in by[k]]); p = p[free(p)]; put(o, p[:, 0], p[:, 1], z(p), rng.random(len(p)) * 6.28, 1, 1, 1)
    for k, o, hh in (("barrier=fence", "fence", 1.15), ("barrier=hedge", "hedge", 1.0), ("barrier=wall", "wall", 1.0), ("barrier=retaining_wall", "wall", .8)):
        L = 0
        for t, g in by[k]:
            try: h = float(str(t.get("height", hh)).split()[0])
            except ValueError: h = hh
            q = shapely.get_coordinates(shapely.segmentize(shapely.LineString(xy(g)), 2.4)); a, b = q[:-1], q[1:]; l = np.hypot(*(b - a).T); m = (a + b) / 2; ok = (l > .1) & free(m) & ~shapely.contains_xy(FOUNTAIN, m) & ~(hudson.railed(m) & (o == "fence"))
            if ok.any(): u = (b - a)[ok] / l[ok, None]; put(o, m[ok, 0], m[ok, 1], np.minimum(z(a[ok]), z(b[ok])) - .05, np.arctan2(u[:, 1], u[:, 0]), l[ok] * 1.02, np.clip(h, .3, 4), 1); L += ok.sum()
        print(o, L)
    for k, o, sp in (("area:natural=scrub", "shrub", 2.6), ("area:natural=shrubbery", "shrub", 1.7), ("area:landuse=flowerbed", "flower", .9)):
        A = 0
        for t, g in by[k]:
            for r in g:
                q = shapely.make_valid(shapely.Polygon(xy(r[0]), [xy(h) for h in r[1:] if len(h) > 3])); x0, y0, x1, y1 = q.bounds
                if q.area > 30000 or q.area < 1: continue
                X, Y = np.meshgrid(np.arange(x0, x1, sp), np.arange(y0, y1, sp)); p = np.column_stack([X.ravel(), Y.ravel()]) + rng.uniform(-.4, .4, (X.size, 2)) * sp; p = p[shapely.contains_xy(q, p)]; p = p[free(p)] if len(p) else p
                if len(p): put(o, p[:, 0], p[:, 1], z(p) - .03, rng.random(len(p)) * 6.28, 1, .7 + .6 * rng.random(len(p)), 1); A += len(p)
        print(o, A)
if __name__ == "__main__":
    buildings(); parks(); hudson.furnish(put, dem, S["road"][0], STRtree(local(shapely.from_geojson([json.dumps(json.loads(l)["geometry"]) for l in __import__("gzip").open(RAW / "footprints.ndjson.gz", "rt", encoding="utf8") if json.loads(l)["geometry"]])))); R = np.concatenate(OUTR); R = R[np.isfinite(R).all(1)]; import subway; low = np.isin(R[:, 0], [KIND[k] for k in "bench plamp basket table hydrant bollard fence hedge wall shrub flower lampb lamph".split()]); R = R[~low | subway.clear(R[:, 1:3])]; long = np.isin(R[:, 0], [KIND[k] for k in ("fence", "wall", "hedge")]); R = R[~long | subway.clear(R[:, 1:3], 1.5)]; import rock; R = R[~shapely.contains_xy(rock.solid(), R[:, 1], R[:, 2])]; np.save(WORK / "details.npy", R.astype("f4")); print({k: int((R[:, 0] == i).sum()) for k, i in KIND.items()}, len(R))
