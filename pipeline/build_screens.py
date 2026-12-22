"""Times Square screens: finds the real walls that face the square and lays framed displays out on them, building by building.
Positions, wall sizes and heights are the surveyed ones; which screen hangs where is an approximation. -> public/tiles/screens.json"""
import collections, json, numpy as np, shapely
from config import *
A = json.loads((WORK / "buildings.json").read_text()); Z = np.load(WORK / "buildings.npz"); V, vo, I, io = Z["V"], Z["vo"], Z["I"], Z["io"]
AX = [((-84, 796), (92, 1389)), ((-143, 846), (219, 1494))]; mid = shapely.MultiLineString(AX)
near = [i for i, a in enumerate(A) if mid.distance(shapely.Point(a["x"], a["n"])) < 78 and a["h"] > 8]; allb = [i for i, a in enumerate(A) if mid.distance(shapely.Point(a["x"], a["n"])) < 160]
hull = {i: shapely.convex_hull(shapely.multipoints(V[vo[i]:vo[i + 1]][:, :2])) for i in allb}; top = {i: V[vo[i]:vo[i + 1]][:, 2].max() for i in allb}
def floor_plan(i, z):
    """outline of the building at height z: everything that has a roof above that height"""
    T = tri(i); T = T[T[:, :, 2].min(1) > z][:, :, :2]; a = np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0])); return shapely.union_all(shapely.polygons(T[a > .2])).buffer(.05)
def tri(i): return V[I[io[i]:io[i + 1]].reshape(-1, 3).astype(int) + (0 if I[io[i]:io[i + 1]].min() >= vo[i] else vo[i])]
def walls(i):
    """vertical planes of one building: (outward normal, offset, along0, along1, z0, z1)"""
    T = tri(i); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1); ok = L > .05; T, n, L = T[ok], n[ok] / L[ok, None], L[ok]; v = np.abs(n[:, 2]) < .1; T, n, L = T[v], n[v], L[v]; c = np.array(hull[i].centroid.coords[0]); G = collections.defaultdict(list)
    for t, m, a in zip(T, n, L):
        m = m[:2] / np.hypot(*m[:2]); m = m if np.dot(t[:, :2].mean(0) - c, m) > 0 else -m; G[(round(np.degrees(np.arctan2(m[1], m[0])) / 6), round(float(np.dot(t[0, :2], m)) / 1.2))].append((t, m, a))
    for g in G.values():
        area = sum(x[2] for x in g) / 2; m = sum(x[1] * x[2] for x in g); m /= np.hypot(*m); P = np.concatenate([x[0] for x in g]); yield m, P, area
out, owner, rng = [], [], np.random.default_rng(46)
def clear(p, m, z, me):
    q = [shapely.Point(*(p + m * d)) for d in (1.5, 6, 12)]; return not any(j != me and top[j] > z and any(hull[j].contains(k) for k in q) for j in allb)
SPECIAL = {1022581: 100, 1024757: 74, 1087187: 60, 1085682: 48, 1024714: 40, 1024727: 40, 1022610: 44, 1076844: 36, 1083718: 36, 1076193: 32}  # buildings known for large sign fronts: sign height in metres
for i in near:
    a, g = A[i], A[i]["g"]; lim = SPECIAL.get(a["bin"], 14 + 20 * rng.random() + (6 if a["h"] < 30 else 0)); plans = {}
    for m, P, area in walls(i):
        z0, z1 = P[:, 2].min(), P[:, 2].max(); lo = max(g + 5.4, z0 + (5.4 if z0 < g + 3 else .5)); hi = min(z1 - .4 + (3 if a["h"] < 26 and z1 > g + a["h"] - 2 else 0), g + lim); H = hi - lo
        if H < 4 or area < 40: continue
        zk = round(min(lo + H / 2, z1 - .5)); plan = plans.get(zk) or plans.setdefault(zk, floor_plan(i, zk))
        for m in (m, -m):  # outdoors is the side with no building on it at this height
            off = float((P[:, :2] @ m).max()); t = np.array([-m[1], m[0]]); al = P[:, :2] @ t; s0, s1 = al.min(), al.max(); w = s1 - s0
            if w < 4: break
            inside = [plan.intersection(shapely.LineString([m * (off + k) + t * s0, m * (off + k) + t * s1])).length / w for k in (-1.2, 1.2)]
            if inside[0] > .6 and inside[1] < .2: break
        else: continue
        if w < 4: continue
        c = m * off + t * (s0 + s1) / 2; q = np.array(mid.interpolate(mid.project(shapely.Point(c))).coords[0]); d = q - c; D = np.hypot(*d); W = w - .5
        if D > 50 or (D > 1 and np.dot(d / D, m) < .3 and not (a["bin"] in SPECIAL and abs(m[1]) > .8)): continue
        if not clear(c, m, lo + H * .5, i): continue
        def add(x0, y0, ww, hh, kind, dep): p = c + t * (x0 + ww / 2 - W / 2); owner.append(a["bin"]); out.append([round(float(p[0]), 2), round(float(p[1]), 2), round(float(lo + y0 + hh / 2), 2), round(float(np.degrees(np.arctan2(m[1], m[0]))), 2), round(float(ww), 2), round(float(hh), 2), dep, kind])
        def fill(x0, y0, W, H, lvl=0):
            """split an area into screens close to 2:1, 1:2 or 1:1 with uneven gaps"""
            r = W / H; big = max(W, H) > (30 if rng.random() < .5 else 20)
            if r > 2.7 or (big and r > 1.25 and lvl < 3): f = rng.uniform(.36, .64) if r < 3.4 else rng.choice([1 / 3, .4, .6]); fill(x0, y0, W * f - .25, H, lvl + 1); fill(x0 + W * f + .25, y0, W * (1 - f) - .25, H, lvl + 1); return
            if r < .40 or (big and r < .8 and lvl < 3): f = rng.uniform(.38, .62); fill(x0, y0, W, H * f - .25, lvl + 1); fill(x0, y0 + H * f + .25, W, H * (1 - f) - .25, lvl + 1); return
            if big and lvl < 2 and .8 <= r <= 1.25: f = rng.uniform(.4, .62); fill(x0, y0, W, H * f - .25, lvl + 1); fill(x0, y0 + H * f + .25, W, H * (1 - f) - .25, lvl + 1); return
            k, asp = min(((0, 2.0), (1, .5), (2, 1.0)), key=lambda q: abs(np.log(r / q[1]))); ww, hh = (W, W / max(r, asp * .8)) if r > asp else (W, H); hh = min(H, W / (asp * .78)); ww = min(W, hh * asp * 1.28); 
            if ww < 1.8 or hh < 1.8: return
            add(x0 + (W - ww) / 2, y0 + (H - hh) * rng.choice([0, .5]), ww, hh, k, float(round(rng.uniform(.35, 1.1), 2)))
        if W > 11 and H > 9 and rng.random() < .75: add(0, 0, W, 1.5, 3, .55); fill(0, 1.9, W, H - 1.9)   # news ribbon above the shops
        else: fill(0, 0, W, H)
pos = np.array([o[:3] for o in out]); n_ads, used = (12, 8, 16, 1), [-1] * len(out)
for i, o in enumerate(out):  # first advert per screen: never the same as a near neighbour of the same shape
    d = np.linalg.norm(pos - pos[i], axis=1); near_ = [j for j in np.argsort(d) if used[j] >= 0 and out[j][7] == o[7]]; last = {}
    for j in near_: last.setdefault(used[j], d[j])
    used[i] = max(rng.permutation(n_ads[o[7]]).tolist(), key=lambda q: last.get(q, 1e9)); 
for o, u in zip(out, used): o.append(u)
(OUT / "screens.json").write_text(json.dumps(out, separators=(",", ":"))); k = collections.Counter(o[7] for o in out); print("screens", len(out), "wide/tall/square/ribbon", [k[i] for i in range(4)], "largest", sorted([(o[4], o[5]) for o in out], key=lambda t: -t[0] * t[1])[:5], "total m2", round(sum(o[4] * o[5] for o in out)))
by = collections.Counter(o_b for o_b in owner); print("no screen on:", [a["bin"] for a in (A[i] for i in near) if a["bin"] in SPECIAL and not by[a["bin"]]], "top:", by.most_common(8))
