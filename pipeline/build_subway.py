"""Signs over the subway stairs: station name and line discs on black, one 256 x 128 cell per sign (needs Windows' Arial Bold) -> tiles/subway.webp, tiles/subway.json"""
import json, re
from PIL import Image, ImageDraw, ImageFont
from config import *
import subway
C = {**dict.fromkeys("123", "#d8332a"), **dict.fromkeys("456", "#00853a"), "7": "#a8349d", **dict.fromkeys("ACE", "#0b43a0"), **dict.fromkeys("BDFM", "#f0641c"), "G": "#6cbe45", **dict.fromkeys("JZ", "#8f5f33"), "L": "#9a9ca0", **dict.fromkeys("NQRW", "#f6c60d"), "S": "#76787a"}
R = subway.rows(); K = sorted({(r[8], r[9]) for r in R}); COLS, k = 8, 2; ROWS = -(-len(K) // COLS); im = Image.new("RGB", (COLS * 256, ROWS * 128), "#0b0b0c"); font = lambda s: ImageFont.truetype("arialbd.ttf", s)
for i, (name, lines) in enumerate(K):
    c = Image.new("RGB", (256 * k, 128 * k), "#0b0b0c"); d = ImageDraw.Draw(c); d.rectangle((0, 9 * k, 256 * k, 11 * k), fill="#d8d8d4"); t = re.sub(r"\bSt\b", "Street", re.sub(r"\bAv\b", "Avenue", name)); t = t if len(t) < 19 else name; s = 31
    parts = [t]
    if d.textlength(t, font(s * k)) > 238 * k: # two lines
        cut = min((m.start() for m in re.finditer(r"[ \-/]", t)), key=lambda p: abs(p - len(t) / 2), default=len(t)); parts = [t[:cut + (t[cut:cut + 1] in "-/")].strip(), t[cut + 1:].strip()]; s = 26
    while max(d.textlength(p, font(s * k)) for p in parts) > 238 * k: s -= 1
    for n, p in enumerate(parts): d.text((9 * k, (17 + n * (s + 1)) * k), p, font=font(s * k), fill="#f4f4f0")
    L = lines.split(); two = len(L) > 8; per = -(-len(L) // 2) if two else max(1, len(L)); r = min(17, 238 / per / 2 - 1.5) if not two else 12.5
    for n, l in enumerate(L):
        x = 9 + r + n % per * (2 * r + 3); y = (87 + n // per * 27) if two else 104; a = l.replace("X", "")[:1]; d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=C.get(a, "#76787a")); d.text((x * k, y * k), a, font=font(int(r * 1.42 * k)), fill="#111" if a in "NQRW" else "#fff", anchor="mm")
    im.paste(c.resize((256, 128), Image.LANCZOS), (i % COLS * 256, i // COLS * 128))
im.save(OUT / "subway.webp", quality=88, method=6); (OUT / "subway.json").write_text(json.dumps(dict(cols=COLS, rows=ROWS, s=[[*r[:8], K.index((r[8], r[9]))] for r in R], names=[" ".join(k) for k in K]), separators=(",", ":")))
print("signs", len(K), im.size, (OUT / "subway.webp").stat().st_size // 1024, "KB")
