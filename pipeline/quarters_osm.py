"""What OpenStreetMap knows about Chinatown and Koreatown: kinds of shops and where they are, Chinese street names, monuments. -> data/work/quarters_osm.json
Shop names are only used to tell whether the sign is written in Chinese or Korean; they are not kept."""
import json, re, sys, osmium
BOX = {"china": (40.7118, 40.7205, -74.0015, -73.9895), "korea": (40.7462, 40.7490, -73.9895, -73.9845)}
CJK, HAN = re.compile("[\u4e00-\u9fff]"), re.compile("[\uac00-\ud7af]")
class H(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.P, s.S, s.M = [], {}, []
    def node(s, o):
        if not o.tags: return
        la, lo = o.location.lat, o.location.lon; z = next((k for k, b in BOX.items() if b[0] < la < b[1] and b[2] < lo < b[3]), None)
        if not z: return
        t = dict(o.tags); alln = " ".join(v for k, v in t.items() if k.startswith("name"))
        if any(k in t for k in ("memorial", "historic", "artwork_type")) or t.get("tourism") == "artwork": s.M.append([o.id, la, lo, {k: t[k] for k in ("name", "historic", "memorial", "artwork_type", "height", "material") if k in t}])
        kind = t.get("shop") or t.get("amenity") or t.get("office") or t.get("healthcare") or t.get("beauty")
        if kind: s.P.append([z, la, lo, kind, t.get("cuisine", ""), int(bool(CJK.search(alln)) or "chinese" in t.get("cuisine", "")), int(bool(HAN.search(alln)) or "korean" in t.get("cuisine", "")), t.get("level", "")])
    def way(s, o):
        n = o.tags.get("name"); zh = o.tags.get("name:zh") or o.tags.get("name:zh-Hant")
        if "highway" in o.tags and n and (zh or o.tags.get("name:ko")):
            try: p = o.nodes[0].location; la, lo = p.lat, p.lon
            except Exception: return
            if any(b[0] < la < b[1] and b[2] < lo < b[3] for b in BOX.values()): s.S[n] = [zh, o.tags.get("name:zh-Hant"), o.tags.get("name:ko")]
        elif o.tags.get("historic") or o.tags.get("memorial"):
            try: p = o.nodes[0].location; la, lo = p.lat, p.lon
            except Exception: return
            if any(b[0] < la < b[1] and b[2] < lo < b[3] for b in BOX.values()): s.M.append(["w%d" % o.id, la, lo, dict(o.tags)])
h = H(); h.apply_file(sys.argv[1], locations=True); json.dump(dict(shops=h.P, streets=h.S, monuments=h.M), open(sys.argv[2], "w", encoding="utf8"), ensure_ascii=False)
print("shops", len(h.P), "streets", h.S); [print(m) for m in h.M]
