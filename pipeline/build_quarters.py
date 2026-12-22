"""Chinatown and Koreatown: Chinese and Korean shop signs, blade signs, lantern strings. -> public/tiles/quarters.json, quarters.webp
Signs hang on the surveyed shop walls. What a shop sells and which language it uses follow the nearest shop OpenStreetMap maps there (quarters_osm.py); the names on the signs are invented, trade words are real."""
import json, re, collections, numpy as np, shapely
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree
from config import *
import build_details as bd
from build_tiles import load, local, Z as dem, TS
O = json.loads((WORK / "quarters_osm.json").read_text(encoding="utf8")); F = "C:/Windows/Fonts/"; rng = np.random.default_rng(32)
# ---- lettering: (local script, english)
CN = dict(food=[("明月海鮮酒家", "BRIGHT MOON SEAFOOD RESTAURANT"), ("雙喜燒臘飯店", "DOUBLE JOY ROAST MEATS"), ("東江麵家", "EAST RIVER NOODLES"), ("竹園點心", "BAMBOO GARDEN DIM SUM"), ("春風茶餐廳", "SPRING BREEZE TEA HOUSE"), ("紅梅餃子館", "RED PLUM DUMPLINGS"), ("福星火鍋", "LUCKY STAR HOT POT"), ("龍門粥麵", "DRAGON GATE CONGEE & NOODLE"), ("手拉麵大王", "HAND-PULLED NOODLES"), ("玉蘭小館", "JADE ORCHID KITCHEN")],
  bake=[("月光麵包西餅", "MOONLIGHT BAKERY"), ("小橋餅屋", "LITTLE BRIDGE CAKES"), ("珍珠奶茶", "BUBBLE TEA"), ("白鶴茶莊", "WHITE CRANE TEA")],
  market=[("海景超級市場", "SEA VIEW SUPERMARKET"), ("新鮮魚市場", "FRESH FISH MARKET"), ("四季生果蔬菜", "FOUR SEASONS FRUIT & VEGETABLES"), ("東橋肉食公司", "EAST BRIDGE MEAT CO"), ("雜貨批發", "GROCERY WHOLESALE")],
  herb=[("松鶴參茸海味", "PINE CRANE GINSENG & DRIED SEAFOOD"), ("長春中西藥房", "EVERGREEN PHARMACY"), ("針灸跌打", "ACUPUNCTURE & HERBS")],
  shop=[("金橋珠寶", "GOLDEN BRIDGE JEWELRY"), ("雲龍禮品", "CLOUD DRAGON GIFTS"), ("平價服裝", "CLOTHING & SHOES"), ("中文書局", "CHINESE BOOKS"), ("電話電器", "PHONES & ELECTRONICS"), ("五金廚具", "HARDWARE & KITCHEN")],
  care=[("麗人髮型屋", "HAIR SALON"), ("足療按摩", "FOOT MASSAGE"), ("明視眼鏡", "OPTICIAN"), ("美甲", "NAILS & BEAUTY")],
  office=[("華東旅行社", "TRAVEL AGENCY"), ("地產保險", "REALTY & INSURANCE"), ("律師會計", "LAW & ACCOUNTING OFFICE"), ("銀行", "SAVINGS BANK")])
KO = dict(food=[("한강 숯불갈비", "HAN RIVER CHARCOAL BBQ"), ("큰집 순두부", "BIG HOUSE TOFU SOUP"), ("서울밤 포차", "SEOUL NIGHT PUB"), ("고향 설렁탕", "HOMETOWN BEEF SOUP"), ("달빛 치킨 & 맥주", "MOONLIGHT FRIED CHICKEN"), ("엄마 손 분식", "KIMBAP & NOODLES"), ("푸른산 냉면", "BLUE MOUNTAIN COLD NOODLES"), ("왕만두", "KING DUMPLINGS")],
  bake=[("봄날 빵집", "SPRING DAY BAKERY"), ("해돋이 떡집", "RICE CAKES"), ("은하수 카페", "MILKY WAY CAFE")],
  market=[("한아름 식품", "KOREAN GROCERY"), ("반찬 & 김치", "SIDE DISHES & KIMCHI")], herb=[("한의원", "ACUPUNCTURE CLINIC"), ("홍삼", "RED GINSENG")],
  shop=[("서점 & 음반", "BOOKS & MUSIC"), ("꽃길 화장품", "FLOWER ROAD COSMETICS"), ("핸드폰", "MOBILE PHONES")], care=[("별빛 노래방", "STARLIGHT KARAOKE"), ("미용실", "HAIR SALON"), ("찜질방 사우나", "SPA & SAUNA"), ("네일 스파", "NAIL SPA"), ("안경", "OPTICIAN")],
  office=[("한미 여행사", "TRAVEL AGENCY"), ("변호사", "LAW OFFICE"), ("영어 학원", "LANGUAGE SCHOOL"), ("치과", "FAMILY DENTAL")])
KINDS = dict(food="restaurant fast_food bar pub food_court food karaoke", bake="cafe bakery pastry ice_cream tea confectionery chocolate", market="supermarket convenience greengrocer seafood butcher deli grocery frozen_food marketplace alcohol tofu farm wholesale", herb="herbalist pharmacy chemist nutrition_supplements traditional_chinese_medicine alternative clinic doctors dentist",
  care="hairdresser beauty massage optician cosmetics perfumery tattoo laundry dry_cleaning", office="bank travel_agency travel_agent estate_agent insurance lawyer accountant tax_advisor company educational_institution school financial employment_agency telecommunication association post_office"); KIND = {v: k for k, s in KINDS.items() for v in s.split()}
SKIP = set("bench waste_basket bicycle_parking post_box bicycle_rental drinking_water vending_machine parking_entrance parking recycling charging_station telephone toilets fountain atm bicycle_repair_station place_of_worship vacant photo_booth public_bookcase construction prison courthouse police".split())
PAL = [((250, 246, 232), (190, 20, 22)), ((190, 22, 24), (255, 226, 96)), ((250, 205, 40), (178, 16, 20)), ((22, 60, 150), (250, 250, 245)), ((14, 92, 56), (255, 224, 110)), ((248, 248, 244), (24, 60, 140)), ((26, 24, 26), (255, 214, 120)), ((214, 84, 22), (255, 250, 235)), ((250, 246, 232), (16, 100, 60)), ((120, 16, 30), (250, 240, 215))]
S = 4096; FW, FH, BW, BH = 1024, 160, 176, 704; im = Image.new("RGB", (S, S), (20, 20, 20)); d = ImageDraw.Draw(im); cells = collections.defaultdict(list); N = [0, 0]; Y1 = FH * 16
def fit(txt, path, size, w): 
    f = ImageFont.truetype(path, size); k = d.textlength(txt, f); return ImageFont.truetype(path, max(12, int(size * min(1, w / k))))
def fascia(z, kind, a, e, pal, style):
    i = N[0]; N[0] += 1; x, y = i % 4 * FW, i // 4 * FH; assert y + FH <= Y1; bg, fg = pal; lf = F + ("msjhbd.ttc" if z == "china" else "malgunbd.ttf"); d.rectangle([x, y, x + FW - 1, y + FH - 1], fill=bg)
    if style == 0: f = fit(a, lf, 88, 900); d.text((x + FW / 2, y + 56), a, fg, f, "mm"); g = fit(e, F + "arialbd.ttf", 38, 900); d.text((x + FW / 2, y + 128), e, fg, g, "mm")
    elif style == 1: f = fit(a, lf, 100, 480); d.text((x + 40, y + FH / 2 - 4), a, fg, f, "lm"); q = d.textlength(a, f) + 70; w = e.split(); m = (len(w) + 1) // 2; [d.text((x + q, y + FH / 2 + (v - .5) * 54), " ".join(t), fg, fit(" ".join(t), F + "georgiab.ttf", 44, FW - q - 40), "lm") for v, t in enumerate((w[:m], w[m:])) if t]
    else: d.rectangle([x, y + 112, x + FW - 1, y + FH - 1], fill=fg); f = fit(a, lf, 86, 900); d.text((x + FW / 2, y + 54), a, fg, f, "mm"); d.text((x + FW / 2, y + 136), e, bg, fit(e, F + "arialbd.ttf", 36, 900), "mm")
    cells[z, kind, "f"].append([x, y])
def blade(z, kind, a, e, pal):
    i = N[1]; N[1] += 1; x, y = i % 23 * BW, Y1 + i // 23 * BH; assert y + BH <= S; bg, fg = pal; d.rectangle([x, y, x + BW - 1, y + BH - 1], fill=bg); d.rectangle([x + 8, y + 8, x + BW - 9, y + BH - 9], outline=fg, width=4); t = a.replace(" ", "").replace("&", "")[:6]; s = min(128, 560 // len(t)); f = ImageFont.truetype(F + ("msjhbd.ttc" if z == "china" else "malgunbd.ttf"), int(s * .92))
    top = y + 36 + (560 - s * len(t)) / 2; [d.text((x + BW / 2, top + s * (j + .5)), c, fg, f, "mm") for j, c in enumerate(t)]; w = e.split(); g = fit(w[-1], F + "arialbd.ttf", 34, BW - 36); d.text((x + BW / 2, y + BH - 52), w[-1], fg, g, "mm"); cells[z, kind, "b"].append([x, y])
n = 0
for z, T in (("china", CN), ("korea", KO)):
    for k, L in T.items():
        for j, (a, e) in enumerate(L): p = PAL[(n * 3 + j) % 10]; fascia(z, k, a, e, p, (n + j) % 3); n += 1
        for j, (a, e) in enumerate(L[:3 if k != "food" else 6]): blade(z, k, a, e, PAL[(n * 7 + j * 3 + 1) % 10])
# the memorial's own inscription, on granite
i = N[0]; x, y = i % 4 * FW, i // 4 * FH; N[0] += 1; d.rectangle([x, y, x + FW - 1, y + FH - 1], fill=(168, 166, 162)); d.text((x + FW / 2, y + 38), "坊烈忠人軍裔華", (52, 50, 48), ImageFont.truetype(F + "msjhbd.ttc", 62), "mm")
for v, t in enumerate(("IN MEMORY OF THE AMERICANS OF", "CHINESE ANCESTRY WHO LOST THEIR LIVES", "IN DEFENSE OF FREEDOM AND DEMOCRACY")): d.text((x + FW / 2, y + 92 + v * 26), t, (60, 58, 56), ImageFont.truetype(F + "georgia.ttf", 26), "mm")
INS = [x, y]; im.save(OUT / "quarters.webp", quality=88, method=6); print("signs drawn", N, "kB", (OUT / "quarters.webp").stat().st_size // 1024)
# ---- streets
gs, P = load("centerline"); nm = [re.sub(r"\s+", " ", (p.get("full_street_name") or "").strip()) for p in P]; bx = lambda names, b: shapely.union_all([shapely.intersection(q, shapely.box(*b)) for q, s, p in zip(gs, nm, P) if s in names and str(p.get("boroughcode")) == "1" and p.get("rw_type") == "1"])
CORE = bx({"MOTT ST", "PELL ST", "DOYERS ST", "BAYARD ST", "MOSCO ST", "ELIZABETH ST", "MULBERRY ST"}, (-1240, -3850, -900, -3540)); CANAL = bx({"CANAL ST", "MOTT ST", "ELIZABETH ST", "BOWERY", "GRAND ST", "HESTER ST"}, (-1200, -3830, -760, -3270)); EAST = bx({"E BROADWAY", "DIVISION ST", "ELDRIDGE ST", "FORSYTH ST", "MARKET ST", "CATHERINE ST"}, (-1010, -3990, -430, -3480)); KOR = bx({"W 32 ST"}, (-222, -160, 15, 20))
ZN = [("china", CORE, .96), ("china", CANAL, .74), ("china", EAST, .72), ("korea", KOR, 1.0)]; ptl = lambda la, lo: local(shapely.points([lo], [la]))[0]
SH = [(p, shapely.get_coordinates(ptl(p[1], p[2]))[0]) for p in O["shops"] if p[3] not in SKIP]; KT = cKDTree(np.array([q for _, q in SH])); T = collections.defaultdict(list); cnt = collections.Counter(); R2 = lambda v: round(float(v), 2)
def row(t, e, n_, y, ry, w, h, dep, c, lit): T[f"{int(e // TS)}_{int(n_ // TS)}"].append([t, R2(e), R2(y), R2(-n_), round(float(ry), 4), R2(w), R2(h), R2(dep), *c, lit]); cnt[t] += 1
def signs(L):
    b, o, n, t, W, wt, bl, g, fl, st, ret, H, h1, fh, bw, k, ry, P, on = (L[v] for v in "b o n t W wt bl g fl st ret H h1 fh bw k ry P on".split()); E = np.concatenate(bd.OUTR); esc = cKDTree(E[E[:, 0] == bd.KIND["escape"]][:, 1:3]); mid = shapely.points(o + t * (W / 2)[:, None])
    done = np.zeros(len(b), bool)
    for z, geo, dens in ZN:
        for a in np.nonzero((shapely.distance(mid, geo) < 17) & (W > 3) & (bl < g + 2) & (fl < 45))[0]:
            c0 = o[a] + t[a] * W[a] / 2; q = shapely.get_coordinates(shapely.ops.nearest_points(geo, shapely.Point(c0))[0])[0]
            if done[a] or np.dot(q - c0, n[a]) < 2: continue  # the wall has to face the street
            done[a] = True; shop = ret[a] > .5 and st[a] != 0; w = min(3, k[a]) * bw[a]
            if not shop and z == "china" and rng.random() > .35: continue
            last = -99
            for q_ in range(max(int(k[a] // 3), 1)):
                u = (q_ + .5) * w; c = o[a] + t[a] * u; r, j = KT.query(c + n[a] * 2); poi = SH[j][0] if r < 14 else None; kind = KIND.get(poi[3], "shop") if poi else rng.choice(["food", "food", "bake", "market", "herb", "shop", "care", "office"]); local_ = poi and (poi[5] if z == "china" else poi[6])
                if not local_ and rng.random() > dens: continue
                A = [a]; one = lambda v: np.array([v]); C = cells[z, kind, "f"]; cell = C[rng.integers(len(C))]; sw = min(w * .95, 9.5); sh = min(h1[a] * .19, 1.25); zc = g[a] + h1[a] * .885
                if on(one(a), one(u), one(zc))[0] and zc - sh / 2 > float(dem(*(c + n[a] * 1.5))) + 2.25: e = P(one(a), one(u))[0]; row(0, *e, zc, ry[a], sw, sh, .22, cell, .35 + .65 * (rng.random() < .55))
                # signs of the businesses upstairs
                for s in range(1, int(min(fl[a], 6 if z == "korea" else 3))):
                    zc2 = g[a] + h1[a] + (s - 1) * fh[a] + bd.SILL[st[a]] * fh[a] - .42
                    if rng.random() > ((.88 - .08 * s) if z == "korea" else .16) or s == 1 and z == "china" and rng.random() < .5: continue
                    if zc2 + .5 > wt[a] or zc2 < float(dem(*(c + n[a] * 1.5))) + 2.7 or not on(one(a), one(u), one(zc2))[0]: continue
                    e = P(one(a), one(u))[0]
                    if esc.query(e)[0] < 3.2: continue
                    k2 = rng.choice(["care", "office", "food", "herb"]); C = cells[z, k2, "f"]; row(0, *e, zc2, ry[a], min(sw * rng.uniform(.55, 1), 6.5), .78, .14, C[rng.integers(len(C))], .3 + .7 * (rng.random() < .5))
                # blade sign at the edge of the shop
                if rng.random() < (.62 if z == "korea" else .36) * (1.25 if local_ else .9):
                    u2 = min(q_ * w + w - .2, W[a] - .3); h = rng.uniform(2.6, 4.6); y0 = g[a] + h1[a] + .35; h = min(h, wt[a] - y0 - .4)
                    if h < 2 or y0 < float(dem(*(c + n[a] * 1.5))) + 2.6 or u2 - last < 3 or not on(one(a), one(u2), one(y0 + h / 2))[0]: continue
                    e = P(one(a), one(u2))[0]
                    if esc.query(e)[0] < 2.7: continue
                    last = u2; C = cells[z, kind, "b"]; row(1, *e, y0 + h / 2, ry[a], .2, h, h / 4, C[rng.integers(len(C))], .35 + .65 * (rng.random() < .6))
    # lanterns: strings over the streets, wall to wall
    seg = np.stack([o, o + t * W[:, None]], 1); LS = shapely.linestrings(seg); tree = shapely.STRtree(LS)
    for names, box in (({"MOTT ST"}, (-1240, -3850, -900, -3560)), ({"PELL ST"}, (-1240, -3850, -900, -3560)), ({"DOYERS ST"}, (-1240, -3806, -900, -3560)), ({"BAYARD ST"}, (-1165, -3850, -900, -3560))):
        for ln in shapely.get_parts(shapely.line_merge(bx(names, box))):
            for s in np.arange(8, ln.length - 6, 10.5):
                p, p2 = (np.array(ln.interpolate(v).coords[0]) for v in (s, s + .5)); v = (p2 - p) / np.linalg.norm(p2 - p); m = np.array([-v[1], v[0]]); ends = []
                for sg in (1, -1):
                    ray = shapely.LineString([p, p + m * sg * 17]); hits = [shapely.intersection(ray, LS[i]) for i in tree.query(ray, predicate="intersects")]; dd = [shapely.distance(shapely.Point(p), h) for h in hits if not h.is_empty]; ends.append(min(dd) if dd else None)
                if None in ends: continue
                A, B = p + m * ends[0], p - m * ends[1]; span = np.linalg.norm(B - A); y0 = float(dem(*p)) + 8.6; q = max(4, int(span / 2.1)); pts = [(A + (B - A) * i / q, y0 - 4 * min(1.1, span * .08) * (i / q) * (1 - i / q)) for i in range(q + 1)]
                for i in range(q):
                    (a0, h0), (a1, h1_) = pts[i], pts[i + 1]; dv = a1 - a0; l = float(np.hypot(*dv)); mid_ = (a0 + a1) / 2; row(3, *mid_, (h0 + h1_) / 2, np.arctan2(dv[0], -dv[1]), .03, .03, np.hypot(l, h1_ - h0), [float(-np.arctan2(h1_ - h0, l)), 0], 0)
                    if i: row(2, *a0, h0 - .42, rng.random() * 6.28, .62, .62, .62, [int(rng.choice([0, 0, 0, 1, 1, 2])), 0], 1)
if __name__ == "__main__":
    import shapely.ops; bd.buildings(signs); c = shapely.get_coordinates(local(shapely.points([-73.9981306, -73.9981064, -73.9981517], [40.7134967, 40.7135042, 40.7134851]))); u = c[1] - c[2]
    arch = dict(x=R2(c[0][0]), z=R2(-c[0][1]), y=R2(dem(*c[0])), ang=round(float(np.arctan2(u[1], u[0])), 4), ins=INS); st = {}
    for k, (la, lo) in dict(lin=(40.7134135, -73.9981631), confucius=(40.7142105, -73.9971129), sun=(40.7157859, -73.9999353)).items(): p = shapely.get_coordinates(ptl(la, lo))[0]; st[k] = [R2(p[0]), R2(dem(*p)), R2(-p[1])]
    (OUT / "quarters.json").write_text(json.dumps(dict(arch=arch, statues=st, tiles=T), separators=(",", ":"))); print(dict(zip(("fascias", "blades", "lanterns", "wires"), (cnt[i] for i in range(4)))), "tiles", list(T), "kB", (OUT / "quarters.json").stat().st_size // 1024, arch, st)
