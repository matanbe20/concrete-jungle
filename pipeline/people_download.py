"""32 pedestrians from the Microsoft Rocketbox avatar library (MIT licence) -> data/raw/people: model, walk clips, 1024 px colour atlas (body | head over hair cards)."""
import concurrent.futures as cf, io, json, urllib.parse, urllib.request, numpy as np
from PIL import Image
from config import *
D = RAW / "people"; D.mkdir(exist_ok=True); H = {"User-Agent": "manhattan3d-pipeline"}
WHO = "Business_Female_01 Business_Female_02 Business_Female_03 Business_Male_02 Business_Male_04 Business_Male_06 Female_Adult_01 Female_Adult_03 Female_Adult_04 Female_Adult_05 Female_Adult_07 Female_Adult_08 Female_Adult_09 Female_Adult_11 Female_Adult_13 Female_Adult_15 Female_Adult_17 Construction_Male_01 Delivery_Male_01 Police_Male_03 Male_Adult_01 Male_Adult_02 Male_Adult_06 Male_Adult_10 Male_Adult_14 Male_Adult_17 Male_Adult_03 Male_Adult_04 Male_Adult_07 Male_Adult_08 Male_Adult_12 Male_Adult_18".split()
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=100).read()
T = [t["path"] for t in json.loads(get("https://api.github.com/repos/microsoft/Microsoft-Rocketbox/git/trees/HEAD?recursive=1"))["tree"] if t["type"] == "blob"]; raw = lambda p: get("https://raw.githubusercontent.com/microsoft/Microsoft-Rocketbox/master/" + urllib.parse.quote(p))
def one(w):
    P = [p for p in T if f"/{w}/" in p]; f, a = D / f"{w}.fbx", D / f"{w}.png"
    if not f.exists(): f.write_bytes(raw(next(p for p in P if p.endswith(f"Export/{w}.fbx"))))
    if not a.exists():
        o = Image.new("RGBA", (1536, 1024), (60, 50, 45, 255)); seen = {}
        for k, box in (("body", (0, 0, 1024)), ("head", (1024, 0, 512)), ("opacity", (1024, 512, 512))):
            q = [p for p in P if p.endswith(f"_{k}_color.tga")]
            if not q: seen[k] = 0; continue
            im = Image.open(io.BytesIO(raw(q[0]))); im = im.convert("RGBA").resize((box[2],) * 2, Image.LANCZOS); o.paste(im, box[:2]); seen[k] = 1
        o.save(a); return w, seen
    return w, "kept"
if __name__ == "__main__":
    for s in "mf":
        for k, n in (("idle", "idle_neutral_01"), ("text", "cell_phone_textmessage"), ("talk", "gestic_talk_neutral_01")):
            f = D / f"{k}_{s}.fbx"
            if not f.exists(): f.write_bytes(raw(next(p for p in T if p.endswith(f"/{s}_{n}.max.fbx"))))
        f = D / f"walk_{s}.fbx"
        if not f.exists(): f.write_bytes(raw(next(p for p in T if p.endswith(f"/{s}_walk_neutral_01.max.fbx"))))
    with cf.ThreadPoolExecutor(6) as x: print(list(x.map(one, WHO)))
