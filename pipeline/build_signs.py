"""Street-name signs: every crossing of two named Manhattan streets gets signs on two opposite real sidewalk corners.
Names come from the city's centerline file; corners are the closest points outside the surveyed roadbeds. -> public/tiles/signs.json"""
import collections, json, re, time
import numpy as np, shapely
from shapely import STRtree
from config import *
from build_tiles import load, TS
t0 = time.time()
FULL = {"AVE OF THE AMERICAS": "6 Av", "CENTRAL PARK W": "Central Park West", "CENTRAL PARK S": "Central Park South", "CENTRAL PARK N": "Central Park North", "ADAM CLAYTON POWELL JR BLVD": "Adam C Powell Jr Blvd", "PARK AVE S": "Park Av South", "FDR DR": "FDR Dr", "W END AVE": "West End Av", **{f"AVE {c}": f"Avenue {c}" for c in "ABCD"}}
WORD = {"AVE": "Av", "FDR": "FDR", "MLK": "MLK", "II": "II", "OF": "of", "THE": "the"}
def nice(s):
    s = re.sub(r"\s+", " ", s.strip())
    if s in FULL: return FULL[s]
    t = " ".join(WORD.get(w, w if re.match(r"^\d", w) else w[:1] + w[1:].lower()) for w in s.split(" ")); t = t.replace("Mac Dougal", "MacDougal").replace("Mc ", "Mc"); t = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), t); return t[0].upper() + t[1:]
SKIP = re.compile(r"\b(EXPY|PKWY|PKY|RAMP|EXIT|ENTRANCE|TUNNEL|BRG|BRIDGE|CONNECTOR|ACCESS|TERMINAL|DRIVEWAY|ALLEY|PEDESTRIAN|TRANSVERSE|EN|ET|UNNAMED|GREENWAY|PATH|PEDPATH|APPROACH|UNDERPASS)\b")
g, P = load("centerline"); rg, RP = load("roadbed"); road = rg[np.array([p["sub_code"] in ("350000", "350010") for p in RP])]; tree = STRtree(road)
N = collections.defaultdict(list)
for q, p in zip(g, P):
    n = (p.get("full_street_name") or "").strip()
    if p.get("rw_type") != "1" or p.get("status") != "2" or str(p.get("boroughcode")) != "1" or not n or SKIP.search(n) or n == "FRANKLIN D ROOSEVELT DR": continue
    for l in shapely.get_parts(q):
        c = np.asarray(l.coords)[:, :2]
        if len(c) < 2: continue
        for a, b in ((c[0], c[1]), (c[-1], c[-2])):
            d = b - a; L = np.hypot(*d)
            if L > .1: N[(round(a[0]), round(a[1]))].append((nice(n), a, d / L))
print("street ends", len(N), round(time.time() - t0, 1), flush=True)
a_, b_ = np.meshgrid(np.arange(2, 30, .5), np.arange(2, 30, .5)); a_, b_ = a_.ravel(), b_.ravel(); order = np.argsort(np.hypot(a_, b_), kind="stable"); a_, b_ = a_[order], b_[order]
C = collections.defaultdict(list)
for L in N.values():
    D = {}
    for n, p, d in L: D.setdefault(n, (p, d))
    K = sorted(D); pair = next(((x, y) for i, x in enumerate(K) for y in K[i + 1:] if abs(D[x][1][0] * D[y][1][1] - D[x][1][1] * D[y][1][0]) > .35), None)
    if not pair: continue
    A, B = pair; p, da = D[A]; db = D[B][1]; near = tree.query(shapely.Point(p), predicate="dwithin", distance=48)
    if not len(near): continue
    R = shapely.buffer(shapely.union_all(road[near]), .75, quad_segs=2); shapely.prepare(R)
    for sa in (1, -1):
        for sb in (1, -1):
            X = p[0] + a_ * da[0] * sa + b_ * db[0] * sb; Y = p[1] + a_ * da[1] * sa + b_ * db[1] * sb; ok = ~shapely.contains_xy(R, X, Y)
            if ok.any(): i = int(np.argmax(ok)); C[pair].append((X[i], Y[i], da * sa, db * sb))
names, T, n = {}, collections.defaultdict(list), 0
for (A, B), Q in C.items():
    left = list(Q)
    while left:
        grp = [q for q in left if np.hypot(q[0] - left[0][0], q[1] - left[0][1]) < 75]; left = [q for q in left if not any(q is r for r in grp)]
        i, j = max(((i, j) for i in range(len(grp)) for j in range(i, len(grp))), key=lambda k: np.hypot(grp[k[0]][0] - grp[k[1]][0], grp[k[0]][1] - grp[k[1]][1]))
        for k in {i, j}:
            x, y, u, v = grp[k]; T[f"{int(x // TS)}_{int(y // TS)}"].append([round(float(x), 2), round(float(y), 2), *[round(float(w), 3) for w in u], names.setdefault(A, len(names)), *[round(float(w), 3) for w in v], names.setdefault(B, len(names))]); n += 1
# second names: Korea Way, and the Chinese names OpenStreetMap maps in Chinatown (the city's bilingual signs)
KW = names.setdefault("Korea Way  한국타운", len(names)); inv = list(names); more = 0
ZH = {"Mott St": "勿街", "Bayard St": "擺也街", "Mulberry St": "摩比利街", "Canal St": "堅尼街", "Elizabeth St": "伊利沙白街", "Eldridge St": "愛烈治街", "Bowery": "包厘"}
for L in T.values():
    for s in L:
        A, B = inv[s[4]], inv[s[7]]
        if "W 32 St" in (A, B) and {A, B} & {"5 Av", "Broadway"}: s.append([int(B == "W 32 St"), KW]); more += 1
        if -1240 < s[0] < -430 and -3900 < s[1] < -3270:
            for i, n_ in ((4, A), (7, B)):
                if n_ in ZH: s[i] = names.setdefault(f"{n_}  {ZH[n_]}", len(names)); more += 1
print("second names", more)
(OUT / "signs.json").write_text(json.dumps(dict(names=list(names), tiles=T), separators=(",", ":")), encoding="utf8")
print("signs", n, "names", len(names), "kB", (OUT / "signs.json").stat().st_size // 1024, round(time.time() - t0, 1)); print(list(names)[:60])
for want in (("5 Av", "E 42 St"), ("7 Av", "W 47 St"), ("Broadway", "Wall St"), ("5 Av", "E 50 St")): print(want, [(s[0], s[1]) for L in T.values() for s in L if {list(names)[s[4]], list(names)[s[7]]} == set(want)])
