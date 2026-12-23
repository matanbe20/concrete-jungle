"""Drawing tools shared by the Times Square adverts (build_ads.py) and the theatre posters (build_shows.py): CC0 product renders and panoramas from Poly Haven, studio backdrops, type."""
import concurrent.futures as cf, urllib.request, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from config import *
Image.MAX_IMAGE_PIXELS = None; A = RAW / "ads"; A.mkdir(exist_ok=True)
MODELS = "Camera_01 vintage_pocket_watch croissant strawberry_chocolate_cake carrot_cake food_pomegranate_01 food_lime_01 lemon boombox Ukulele_01 tea_set_01".split()
HDRIS = "umhlanga_sunrise venice_sunset spiaggia_di_mondello shanghai_bund pink_sunrise autumn_forest_04 table_mountain_1".split()
def get(k):
    f = A / (k + (".png" if k in MODELS else ".jpg")); u = f"https://cdn.polyhaven.com/asset_img/primary/{k}.png?height=1024" if k in MODELS else f"https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/{k}.jpg"
    if not f.exists(): b = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "manhattan3d-pipeline"}), timeout=90).read(); f.write_bytes(b)
    return k
with cf.ThreadPoolExecutor(6) as x: print("sources", len(list(x.map(get, MODELS + HDRIS))), flush=True)
def cut(k, box=None):
    im = Image.open(A / f"{k}.png").convert("RGBA"); im = im.crop([int(v * s) for v, s in zip(box, im.size * 2)]) if box else im; return im.crop(im.getchannel("A").getbbox())
_p = {}
def view(k, w, h, yaw, pitch=4, fov=75):
    """perspective photo out of a panorama"""
    if k not in _p: _p[k] = np.asarray(Image.open(A / f"{k}.jpg").convert("RGB").resize((8192, 4096), Image.LANCZOS))
    P = _p[k]; f = w / 2 / np.tan(np.radians(fov / 2)); X, Y = np.meshgrid(np.arange(w) - w / 2 + .5, h / 2 - np.arange(h) - .5); a = np.radians(pitch); y, z = Y * np.cos(a) + f * np.sin(a), f * np.cos(a) - Y * np.sin(a)
    u = (np.arctan2(X, z) / (2 * np.pi) + yaw / 360) % 1 * 8192; v = (.5 - np.arctan2(y, np.hypot(X, z)) / np.pi) * 4096
    return Image.fromarray(P[np.clip(v, 0, 4095).astype(int), u.astype(int) % 8192])
def grade(im, c=1.12, s=1.15):
    a = np.asarray(im).astype("f4") / 255; l = a.mean(2, keepdims=True); a = l + (a - l) * s; a = np.clip((a - .5) * c + .5, 0, 1); return Image.fromarray((a * 255).astype("u1"))
def studio(w, h, lo, hi, cx=.5, cy=.45, r=.75, floor=None):
    """lit seamless backdrop: soft pool of light, darker edges, optional floor line"""
    X, Y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h)); d = np.hypot((X - cx) * w, (Y - cy) * h) / (r * max(w, h)); t = np.clip(1 - d, 0, 1) ** 1.5; t = t[..., None]; a = np.array(lo) * (1 - t) + np.array(hi) * t
    if floor: a *= (1 - .28 * (np.clip((Y - floor) / .015, 0, 1) * np.clip(1.25 - (Y - floor) * 2, 0, 1)))[..., None]
    a += np.random.default_rng(3).normal(0, 1.6, a.shape); return Image.fromarray(np.clip(a, 0, 255).astype("u1"))
def put(bg, ob, cx, base, height, rot=0, shadow=.55, reflect=.22, light=1.08):
    w, h = bg.size; ob = ob.rotate(rot, expand=True, resample=Image.BICUBIC); s = height * h / ob.height; ob = ob.resize((max(1, int(ob.width * s)), max(1, int(ob.height * s))), Image.LANCZOS); x, y = int(cx * w - ob.width / 2), int(base * h - ob.height); al = ob.getchannel("A")
    if shadow: m = Image.new("L", bg.size); sh = al.resize((int(ob.width * 1.04), max(2, int(ob.height * .13)))); m.paste(sh, (x - int(ob.width * .02), int(base * h - sh.height * .55)), sh); bg.paste((0, 0, 0), mask=m.filter(ImageFilter.GaussianBlur(h * .022)).point(lambda v: int(v * shadow)))
    if reflect: fl = ob.transpose(Image.FLIP_TOP_BOTTOM); g = Image.fromarray((np.clip(1 - np.linspace(0, 1, fl.height) * 3.2, 0, 1)[:, None] * np.ones(fl.width) * 255 * reflect).astype("u1")); bg.paste(fl.convert("RGB"), (x, y + ob.height - 2), ImageChops.multiply(fl.getchannel("A"), g))
    rgb = Image.fromarray(np.clip(np.asarray(ob.convert("RGB")).astype("f4") * light, 0, 255).astype("u1")); bg.paste(rgb, (x, y), al); return bg
F = {"sans": "seguisb.ttf", "light": "segoeuil.ttf", "bold": "ariblk.ttf", "serif": "georgia.ttf", "serifi": "georgiai.ttf", "didot": "BOD_R.TTF", "narrow": "bahnschrift.ttf"}
def font(n, s):
    for f in (F[n], "georgia.ttf", "DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, int(s))
        except OSError: pass
def text(im, s, x, y, size, f="sans", c=(255, 255, 255), track=0, anchor="m", glow=0):
    w, h = im.size; ft = font(f, size * h); d = ImageDraw.Draw(im); W = sum(d.textlength(ch, ft) for ch in s) + track * size * h * (len(s) - 1); px = x * w - (W / 2 if anchor == "m" else W if anchor == "r" else 0); assert px > w * .015 and px + W < w * .985, (s, px, W, w)
    if glow: m = Image.new("L", im.size); q = px; D = ImageDraw.Draw(m); [(D.text((q + sum(d.textlength(t, ft) + track * size * h for t in s[:i]), y * h), ch, 255, ft, anchor="ls")) for i, ch in enumerate(s)]; im.paste(c, mask=m.filter(ImageFilter.GaussianBlur(size * h * .16)).point(lambda v: int(v * glow)))
    for ch in s: d.text((px, y * h), ch, c, ft, anchor="ls"); px += d.textlength(ch, ft) + track * size * h
    return im
def shade(im, side="bottom", k=.65, size=.5):
    w, h = im.size; Y = np.linspace(0, 1, h)[:, None] * np.ones(w); X = np.linspace(0, 1, w)[None] * np.ones((h, 1)); t = {"bottom": Y, "top": 1 - Y, "left": 1 - X, "right": X}[side]; m = np.clip((t - (1 - size)) / size, 0, 1) ** 1.3 * k; return Image.fromarray((np.asarray(im) * (1 - m[..., None])).astype("u1"))
W_, T_, Q_ = (1024, 512), (512, 1024), (512, 512); ink = (24, 22, 24)
def rays(w, h, col, n=9, cx=.5, cy=1.05):
    im = Image.new("RGB", (w, h), (6, 5, 12)); L = np.zeros((h, w), "f4"); rng = np.random.default_rng(8)
    for i in range(n): m = Image.new("L", (w, h)); a = -1.15 + 2.3 * i / (n - 1) + rng.normal(0, .04); ImageDraw.Draw(m).polygon([(cx * w, -.05 * h), (cx * w + np.sin(a - .06) * 2 * h, np.cos(a - .06) * 2 * h), (cx * w + np.sin(a + .06) * 2 * h, np.cos(a + .06) * 2 * h)], fill=255); L += np.asarray(m.filter(ImageFilter.GaussianBlur(9))) / 255 * rng.uniform(.25, .7)
    Y = np.linspace(1, .25, h)[:, None]; return Image.fromarray(np.clip(np.asarray(im) + (L * Y)[..., None] * np.array(col), 0, 255).astype("u1"))
