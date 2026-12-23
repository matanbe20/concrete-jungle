"""Artwork for the theatre district: posters and marquee boards of 16 invented shows, and the theatres' names in plain lettering. -> public/tiles/shows.webp
Atlas 4096 x 4096: posters 512 x 768 (8 a row), boards 1024 x 160 (4 a row, from 1536), names 1024 x 128 (4 a row, from 2176), upright names 96 x 640 (42 a row, from 3456)."""
import json, sys
from art import *
from PIL import ImageFilter
P_ = (512, 768); rngs = np.random.default_rng
def grad(top, bot, size=P_): w, h = size; Y = np.linspace(0, 1, h)[:, None, None]; return Image.fromarray(np.broadcast_to(np.array(top) * (1 - Y) + np.array(bot) * Y, (h, w, 3)).astype("u1").copy())
def disc(im, x, y, r, c, glow=0):
    w, h = im.size; m = Image.new("L", im.size); ImageDraw.Draw(m).ellipse([x * w - r * w, y * h - r * w, x * w + r * w, y * h + r * w], fill=255)
    if glow: im.paste(c, mask=m.filter(ImageFilter.GaussianBlur(r * w * .5)).point(lambda v: int(v * glow)))
    im.paste(c, mask=m.filter(ImageFilter.GaussianBlur(.8))); return im
def skyline(im, base, c, seed, lit=None, hi=.34):
    w, h = im.size; g = rngs(seed); d = ImageDraw.Draw(im); x = -10
    while x < w:
        ww = int(g.integers(24, 62)); hh = int(h * g.uniform(.08, hi)); y = int(base * h) - hh; d.rectangle([x, y, x + ww, h], fill=c)
        if g.random() < .3: d.polygon([(x + ww * .3, y), (x + ww * .5, y - hh * .3), (x + ww * .7, y)], fill=c)
        if lit: [d.rectangle([a, b, a + 4, b + 6], fill=lit) for a in range(x + 6, x + ww - 7, 10) for b in range(y + 8, int(base * h) - 6, 14) if g.random() < .38]
        x += ww + int(g.integers(0, 6))
    return im
def stars(im, n, seed, lim=.6):
    g = rngs(seed); d = ImageDraw.Draw(im); [d.ellipse([x, y, x + r, y + r], fill=(255, 250, 225)) for x, y, r in zip(g.uniform(0, im.width, n), g.uniform(0, im.height * lim, n), g.uniform(1, 3.4, n))]; return im
def burst(c1, c2, n=18, cx=.5, cy=.6, size=P_):
    w, h = size; X, Y = np.meshgrid(np.arange(w) - cx * w, np.arange(h) - cy * h); a = (np.arctan2(Y, X) / (2 * np.pi) * n) % 1 > .5; return Image.fromarray(np.where(a[..., None], np.array(c1), np.array(c2)).astype("u1")).filter(ImageFilter.GaussianBlur(.7))
def rain(im, seed, c=(255, 214, 190)): g = rngs(seed); d = ImageDraw.Draw(im); [d.line([x, y, x - 7, y + 34], fill=c, width=1) for x, y in zip(g.uniform(0, im.width + 30, 170), g.uniform(-30, im.height, 170))]; return im
def confetti(im, seed):
    g = rngs(seed); d = ImageDraw.Draw(im)
    for _ in range(260): x, y, a = g.uniform(0, im.width), g.uniform(0, im.height), g.uniform(0, 3.14); u = np.array([np.cos(a), np.sin(a)]) * g.uniform(6, 13); v = np.array([-u[1], u[0]]) * .45; p = np.array([x, y]); d.polygon([tuple(p + u + v), tuple(p + u - v), tuple(p - u - v), tuple(p - u + v)], fill=[(255, 70, 110), (255, 205, 50), (60, 190, 255), (90, 220, 130), (255, 255, 255)][g.integers(5)])
    return im
def curtain(c, size=P_): w, h = size; X = np.arange(w); s = .62 + .38 * np.sin(X / w * 2 * np.pi * 9 + .7 * np.sin(X / 40)); return Image.fromarray((np.array(c)[None, None] * s[None, :, None] * np.linspace(1, .55, h)[:, None, None]).astype("u1"))
def title(im, lines, y, size, f="bold", c=(255, 255, 255), step=1.02, glow=0, track=.0):
    d = ImageDraw.Draw(im); size *= min(1, *(.92 * im.width / (sum(d.textlength(ch, font(f, size * im.height)) for ch in s) + track * size * im.height * len(s)) for s in lines))
    for i, s in enumerate(lines): im = text(im, s, .5, y + i * size * step, size, f, c, track, glow=glow)
    return im
foot = lambda im, s, c=(255, 255, 255): text(im, s, .5, .955, .026, "sans", c, .14)
def ladder(im): d = ImageDraw.Draw(im); [d.rectangle([x, 330, x + 78, 700], outline=(255, 214, 120), width=3) for x in (178, 256)]; [d.ellipse([170 + i * 26, 292, 182 + i * 26, 304], fill=(255, 214, 120) if i != 4 else (255, 60, 40)) for i in range(7)]; return im
def trains(im): d = ImageDraw.Draw(im); [(d.line([(0, 250 + i * 48), (150 + i * 14, 250 + i * 48), (300 + i * 8, 420 + i * 30), (512, 420 + i * 30)], fill=c, width=17, joint="curve"), d.ellipse([60 + i * 9, 242 + i * 48, 76 + i * 9, 258 + i * 48], fill=(255, 255, 255))) for i, c in enumerate([(238, 53, 46), (255, 99, 25), (252, 204, 10), (0, 147, 60), (0, 57, 166), (185, 51, 173)])]; return im
def wheel(im):
    d = ImageDraw.Draw(im); cx, cy, r = 256, 330, 170
    for k in range(16): a = k * np.pi / 8; q = (cx + r * np.cos(a), cy + r * np.sin(a)); d.line([(cx, cy), q], fill=(255, 236, 190), width=3); d.rounded_rectangle([q[0] - 13, q[1] - 3, q[0] + 13, q[1] + 18], 6, fill=[(255, 90, 80), (255, 200, 60), (80, 200, 220)][k % 3])
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 236, 190), width=6); d.line([(cx, cy), (150, 640)], fill=(255, 236, 190), width=8); d.line([(cx, cy), (362, 640)], fill=(255, 236, 190), width=8)
    for k in range(4): y = 600 + k * 40; d.polygon([(x, y + 13 * np.sin(x / 34 + k * 1.7)) for x in range(-5, 520, 6)] + [(520, 768), (-5, 768)], fill=(20 + k * 6, 80 - k * 12, 130 - k * 18))
    return im
SHOWS = [  # title, board colours (letters, ground), poster
    ("Midnight on Mercer", (255, 226, 150), (12, 10, 30), lambda: foot(title(skyline(stars(disc(grad((10, 12, 50), (70, 40, 110)), .68, .30, .17, (255, 238, 196), .5), 90, 1), .93, (8, 8, 22), 3, (255, 208, 110)), ["MIDNIGHT", "ON MERCER"], .52, .092, "didot", (255, 226, 150), 1.2, .6), "A NEW MUSICAL")),
    ("Small Hours", (255, 236, 150), (10, 16, 60), lambda: foot(title(put(rays(*P_, (90, 130, 255), 7), cut("Ukulele_01"), .5, .84, .52, 12, .4, .1, 1.25), ["SMALL", "HOURS"], .15, .12, "bold", (255, 236, 150)), "THE LATE NIGHT MUSICAL")),
    ("Velvet Avenue", (255, 220, 170), (110, 8, 30), lambda: foot(title(curtain((205, 18, 48)), ["Velvet", "Avenue"], .44, .15, "serifi", (255, 222, 170), .98, .5), "A LOVE STORY WITH TAP SHOES", (255, 222, 170))),
    ("The Last Elevator Man", (255, 214, 120), (24, 22, 26), lambda: foot(title(ladder(grad((44, 34, 30), (14, 12, 14))), ["THE LAST", "ELEVATOR MAN"], .13, .082, "narrow", (255, 214, 120), 1.15, 0, .04), "A COMEDY IN FORTY FLOORS", (255, 214, 120))),
    ("Salt & Thunder", (255, 255, 255), (6, 66, 96), lambda: foot(title(grade(view("table_mountain_1", *P_, 40, 10, 60), 1.3, .7), ["SALT &", "THUNDER"], .20, .118, "narrow", (255, 255, 255), 1.05, .7), "THE EPIC RETURNS")),
    ("Nine Trains Home", (20, 20, 22), (250, 206, 20), lambda: foot(title(trains(grad((246, 244, 236), (232, 228, 216))), ["Nine", "Trains", "Home"], .79, .066, "sans", (20, 20, 22), .95), "A NEW PLAY", (20, 20, 22))),
    ("Tin Pan Sally", (255, 60, 70), (255, 238, 200), lambda: foot(title(burst((255, 196, 60), (255, 236, 190)), ["TIN PAN", "SALLY"], .50, .15, "bold", (212, 24, 48), 1.0), "SHE PLAYS IT LOUD", (120, 20, 30))),
    ("Rooftop Season", (255, 255, 255), (255, 104, 70), lambda: foot(title(skyline(disc(grad((255, 120, 90), (255, 214, 130)), .5, .56, .24, (255, 246, 214), .4), .97, (92, 34, 74), 8, (255, 190, 110), .30), ["ROOFTOP", "SEASON"], .17, .112, "narrow", (255, 255, 255), 1.0), "THREE FRIENDS   ONE FIRE ESCAPE")),
    ("The Clockmaker's Waltz", (240, 220, 180), (30, 34, 58), lambda: foot(title(put(studio(*P_, (12, 14, 30), (82, 92, 140), .5, .56, .6), cut("vintage_pocket_watch"), .5, .86, .54, light=1.25), ["The Clockmaker's", "Waltz"], .15, .078, "serifi", (244, 226, 186), 1.15), "IN THREE-QUARTER TIME", (244, 226, 186))),
    ("Copper & Rain", (255, 176, 110), (20, 44, 48), lambda: foot(title(rain(skyline(grad((26, 66, 72), (196, 104, 58)), .95, (22, 28, 34), 15, (255, 176, 100)), 4), ["Copper", "& Rain"], .24, .135, "didot", (255, 206, 160), 1.05, .5), "A MEMORY PLAY")),
    ("Hello, Halloran", (255, 255, 255), (0, 128, 96), lambda: foot(title(burst((0, 140, 104), (0, 116, 88), 26, .5, .42), ["HELLO,", "HALLORAN!"], .44, .105, "bold", (255, 255, 255), 1.15), "THE NEIGHBOR IS COMING UP")),
    ("Saint of Canal Street", (255, 240, 190), (150, 24, 20), lambda: foot(title(skyline(disc(grad((150, 20, 22), (60, 8, 16)), .5, .33, .21, (255, 206, 90), .7), .92, (18, 6, 10), 22, (255, 196, 90), .3), ["SAINT OF", "CANAL STREET"], .60, .084, "narrow", (255, 240, 190), 1.12, .5, .02), "BASED ON NOBODY YOU KNOW")),
    ("Mr. Pemberton Regrets", (24, 24, 28), (236, 226, 204), lambda: foot(title(put(studio(*P_, (206, 190, 160), (246, 238, 220), .5, .6, floor=.8), cut("tea_set_01"), .5, .86, .28, light=1.05), ["Mr. Pemberton", "Regrets"], .20, .084, "didot", (28, 26, 30), 1.2), "A FARCE WITH TEA", (28, 26, 30))),
    ("Confetti", (255, 70, 130), (255, 250, 245), lambda: foot(title(confetti(grad((250, 246, 252), (255, 226, 236)), 6), ["CON", "FET", "TI!"], .36, .20, "bold", (230, 30, 100), .95), "THE PARTY MUSICAL", (120, 20, 60))),
    ("The Understudy's Ghost", (170, 255, 224), (8, 28, 32), lambda: foot(title(rays(*P_, (60, 220, 180), 5), ["THE", "UNDERSTUDY'S", "GHOST"], .52, .088, "didot", (200, 255, 234), 1.15, .8), "SHE KNOWS EVERY LINE", (170, 255, 224))),
    ("Ferris & the Flood", (255, 236, 190), (16, 60, 104), lambda: foot(title(wheel(grad((44, 34, 90), (240, 130, 90))), ["FERRIS &", "THE FLOOD"], .84, .075, "narrow", (255, 246, 216), 1.05, .4), "A NEW MUSICAL"))]
T = json.loads((OUT / "theatres.json").read_text()); O = Image.new("RGB", (4096, 4096))
def fit(im, s, y, size, f, c, track=.0, lim=.93, glow=0):
    d = ImageDraw.Draw(im); W = sum(d.textlength(ch, font(f, size * im.height)) for ch in s) + track * size * im.height * (len(s) - 1); return text(im, s, .5, y, size * min(1, lim * im.width / W), f, c, track, glow=glow)
for i, (n, c, g, f) in enumerate(SHOWS):
    O.paste(f(), (i % 8 * 512, i // 8 * 768)); b = Image.new("RGB", (1024, 160), g); O.paste(fit(b, n.upper(), .74, .72, "narrow", c, .03), (i % 4 * 1024, 1536 + i // 4 * 160))
for i, t in enumerate(T):
    b = Image.new("RGB", (1024, 128), (250, 246, 236)); O.paste(fit(b, t[0].upper(), .76, .72, "narrow", (16, 14, 16), .10), (i % 4 * 1024, 2176 + i // 4 * 128))
    s = t[0].split()[-1].upper().replace(".", "") if len(t[0]) > 10 else t[0].upper(); u = Image.new("RGB", (96, 640), (10, 8, 14)); d = ImageDraw.Draw(u); k = min(72, 610 / len(s)); ft = font("narrow", k * 1.02); [d.text((48, 320 + (j - (len(s) - 1) / 2) * k), ch, (255, 244, 214), ft, anchor="mm") for j, ch in enumerate(s)]; O.paste(u, (i * 96, 3456))
O.save(OUT / "shows.webp", quality=86, method=5); print("shows.webp kB", (OUT / "shows.webp").stat().st_size // 1024); O.resize((1600, 1600), Image.LANCZOS).save("shots/shows.png")
