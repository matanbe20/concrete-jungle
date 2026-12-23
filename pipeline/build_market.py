"""Pictures for the curved market display at Broadway and 43rd Street: four scenes in one image (2 x 2). Companies and figures are invented. -> public/tiles/market.webp"""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from config import *
W, H = 1024, 1024; UP, DN, INK, DIM, BG = (46, 226, 138), (255, 82, 86), (244, 248, 255), (132, 158, 196), (4, 12, 30); rng = np.random.default_rng(43)
def fnt(s, w=700):
    f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", s)
    try: f.set_variation_by_axes([w, 75])
    except Exception: pass
    return f
def base(top=(5, 26, 66), low=(2, 8, 22)):
    y = np.linspace(0, 1, H)[:, None, None]; a = np.array(top) * (1 - y) + np.array(low) * y; return Image.fromarray(np.broadcast_to(a, (H, W, 3)).astype("u1").copy())
def walk(n, a, b, vol, seed):
    r = np.random.default_rng(seed); w = np.cumsum(r.normal(0, vol, n)); w -= np.linspace(w[0], w[-1], n); return np.linspace(a, b, n) + w
def glow(im, layer, r=14): b = layer.filter(ImageFilter.GaussianBlur(r)); im.paste(Image.new("RGB", im.size, (0, 0, 0)), (0, 0), Image.new("L", im.size, 0)); a = np.asarray(im).astype("f4") + np.asarray(b).astype("f4") * .8 + np.asarray(layer).astype("f4"); return Image.fromarray(np.clip(a, 0, 255).astype("u1"))
def chart(im, box, Y, col, fill=True, grid=5):
    x0, y0, x1, y1 = box; d = ImageDraw.Draw(im); [d.line([(x0, y0 + (y1 - y0) * k / grid), (x1, y0 + (y1 - y0) * k / grid)], fill=(24, 52, 98), width=2) for k in range(grid + 1)]
    q = (Y - Y.min()) / (Y.max() - Y.min()); P = [(x0 + (x1 - x0) * i / (len(Y) - 1), y1 - (y1 - y0) * (.06 + .88 * v)) for i, v in enumerate(q)]
    if fill:
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(P + [(x1, y1), (x0, y1)], fill=255); g = Image.fromarray((np.clip(1 - (np.arange(H) - y0) / (y1 - y0), 0, 1)[:, None] * np.ones((1, W)) * 130).astype("u1")); im.paste(Image.new("RGB", im.size, col), (0, 0), Image.composite(g, Image.new("L", im.size, 0), m))
    L = Image.new("RGB", im.size); ImageDraw.Draw(L).line(P, fill=col, width=9, joint="curve"); return glow(im, L)
# 1: the index of the day
a = chart(base(), (0, 560, W, 1000), walk(150, 0, 5, .33, 4), UP); d = ImageDraw.Draw(a); d.text((60, 28), "MARKETS TODAY", font=fnt(74, 600), fill=DIM); d.text((52, 128), "18,204.36", font=fnt(250), fill=INK); d.polygon([(64, 502), (104, 432), (144, 502)], fill=UP); d.text((170, 412), "+212.40   +1.18%", font=fnt(100), fill=UP)
# 2: the board
CO = [("NORD", "Nörd Furniture", 84.12, 2.4), ("HLDN", "Halden Cameras", 212.60, 1.1), ("SNDT", "Send It", 47.35, -0.8), ("ENCR", "Encore Stages", 31.08, 3.7), ("SVAL", "Svalbard Air", 118.44, -1.6), ("MRCR", "Mercer Books", 22.91, .6), ("HRBR", "Harbor Ferry", 63.70, 1.9), ("BDGA", "Bodega Foods", 95.27, -.3)]
b = base((4, 16, 44), (3, 10, 28)); d = ImageDraw.Draw(b)
for i, (t, n, p, c) in enumerate(CO):
    y = i * 128; col = UP if c > 0 else DN; d.rectangle([0, y, W, y + 124], fill=(8, 28, 64) if i % 2 else (5, 19, 48)); d.text((44, y + 14), t, font=fnt(92), fill=INK); d.text((600, y + 12), f"{p:.2f}", font=fnt(96, 600), fill=INK, anchor="ra"); d.rounded_rectangle([660, y + 24, 984, y + 104], 14, fill=tuple(int(v * .62) for v in col)); d.text((822, y + 62), f"{c:+.1f}%", font=fnt(82), fill=INK, anchor="mm")
# 3: candles
c = base((3, 10, 28), (4, 20, 52)); d = ImageDraw.Draw(c); [d.line([(0, y), (W, y)], fill=(20, 44, 84), width=2) for y in range(230, 1000, 128)]; d.text((60, 8), "TRADING NOW", font=fnt(98), fill=INK); Y = walk(27, 760, 330, 42, 9); L = Image.new("RGB", c.size); e = ImageDraw.Draw(L)
for i in range(26): x = 24 + i * 38; o, q = Y[i], Y[i + 1]; col = UP if q < o else DN; e.line([(x + 12, min(o, q) - rng.uniform(8, 50)), (x + 12, max(o, q) + rng.uniform(8, 50))], fill=col, width=4); e.rectangle([x, min(o, q), x + 25, max(max(o, q), min(o, q) + 6)], fill=col); v = rng.uniform(20, 90); e.rectangle([x, 1000 - v, x + 25, 1000], fill=tuple(k // 3 for k in col))
c = glow(c, L, 10)
# 4: the bell
g = base((0, 98, 196), (0, 38, 110)); d = ImageDraw.Draw(g); [d.line([(W * k / 9 - 300, H), (W * k / 9 + 500, 0)], fill=(10, 112, 212), width=26) for k in range(-3, 12)]
for t, y, s, f in (("WALL STREET", 150, 190, INK), ("OPENING BELL", 404, 88, (150, 212, 255)), ("9:30 AM", 520, 270, INK), ("CLOSING BELL 4:00 PM", 850, 98, (150, 212, 255))): d.text((W / 2, y), t, font=fnt(s), fill=f, anchor="ma")
im = Image.new("RGB", (2 * W, 2 * H)); [im.paste(k, ((i % 2) * W, (i // 2) * H)) for i, k in enumerate((a, b, c, g))]; f = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "public/tiles/market.webp"); im.save(f, quality=88); print(f, im.size)
