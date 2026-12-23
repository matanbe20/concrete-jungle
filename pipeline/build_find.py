"""Search index for the address box: every official address point and named place in Manhattan, tied to the building it belongs to.
Output: public/tiles/find.bin (gzipped JSON, columns to keep it small). Run after export_raw.py. Social-service listings are left out on purpose."""
import collections, gzip, json, re
from config import *
A = json.loads((WORK / "buildings.json").read_text()); ix = {b: i for i, a in enumerate(A) if "twin" not in a for b in [a["bin"], *a.get("also", [])]}
def rows(n):
    with gzip.open(RAW / f"{n}.ndjson.gz", "rt", encoding="utf8") as f:
        for l in f: j = json.loads(l); x, y = to_m.transform(*j["geometry"]["coordinates"][:2]); yield j["properties"], x - OX, y - OY
WORD = dict(ST="Street", AVE="Avenue", PL="Place", BLVD="Boulevard", DR="Drive", RD="Road", TER="Terrace", SQ="Square", PLZ="Plaza", LN="Lane", ALY="Alley", PKWY="Parkway", CIR="Circle", CT="Court", VLG="Village", HL="Hill", PK="Park", GRN="Green", FDR="FDR", JR="Jr", MTA="MTA", NYC="NYC", US="US", YMCA="YMCA", FDNY="FDNY", NYPD="NYPD", HRA="HRA", UN="UN", CUNY="CUNY", NYCHA="NYCHA", NYU="NYU", PS="PS", IS="IS", II="II", III="III", OF="of", THE="the", AND="and", AT="at", FOR="for", IN="in")
ordinal = lambda n: f"{n}{'th' if n % 100 in (11, 12, 13) else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
def street(s):
    T = s.split(); o = []
    for k, t in enumerate(T):
        if k == 0 and len(T) > 2 and t in ("E", "W"): o.append({"E": "East", "W": "West"}[t])
        elif k == 0 and len(T) == 2 and t in ("E", "W") and T[1] not in ("RD", "DR"): o.append({"E": "East", "W": "West"}[t])
        elif k == len(T) - 1 and k and t in "NSEW" and T[0] not in ("AVE",): o.append(dict(N="North", S="South", E="East", W="West")[t])
        elif t.isdigit() and k + 1 < len(T) and T[k + 1] in ("ST", "AVE", "DR", "RD", "WALK"): o.append(ordinal(int(t)))
        else: o.append(WORD.get(t) if t in WORD and not (k == 0 and t in ("THE", "ST")) else t if len(t) == 1 else t.capitalize())
    r = " ".join(o); return re.sub(r"\b(Mac|Mc) (\w)", lambda m: m[1] + m[2].upper(), r).replace("D'auria", "D'Auria")
def place(s):
    o = [WORD[t] if t in WORD and t not in ("ST", "PL", "DR") and (k or t not in ("THE", "OF")) else t if re.fullmatch(r"[A-Z]?\d+[A-Z]?|[B-DF-HJ-NP-TV-XZ]{2,4}", t) and t not in ("ST", "DR", "MT", "PL", "FT") else re.sub(r"[A-Z]+(?:'[A-Z]+)?", lambda m: m[0].capitalize(), t) for k, t in enumerate(s.split())]
    return " ".join(o)
S = collections.defaultdict(dict); miss = 0
for p, x, n in rows("addresses"):
    b = ix.get(int(float(p["bin"] or 0)))
    if b is None or not p["house_number"] or not p["full_street_name"]: miss += 1; continue
    h = p["house_number"] + (("" if p["house_number_suffix"][0].isalpha() and len(p["house_number_suffix"]) == 1 else " ") + p["house_number_suffix"].replace("REAR", "Rear") if p["house_number_suffix"] else "") + (f"-{p['house_number_range']}{p['house_number_range_suffix'] or ''}" if p["house_number_range"] else "")
    S[street(p["full_street_name"])].setdefault(h, (b, round(x), round(n)))
names = sorted(S); num = lambda h: (int(re.match(r"\d+", h)[0]) if h[0].isdigit() else 0, h); cnt, hn, bi, px, pn = [], [], [], [], []
for s in names:
    L = sorted(S[s].items(), key=lambda e: num(e[0])); cnt.append(len(L))
    for h, (b, x, n) in L: hn.append(h); bi.append(b); px.append(x); pn.append(n)
own = collections.defaultdict(list); k = 0
for s, c in zip(names, cnt):
    for q in range(c): own[bi[k]].append((k, f"{hn[k]} {s}")); k += 1
canon = lambda t: re.sub(r"(\d+)(ST|ND|RD|TH)\b", r"\1", t.upper()).replace("STREET", "ST").replace("AVENUE", "AVE").replace("EAST ", "E ").replace("WEST ", "W ").replace("PLACE", "PL")
SHORT = dict(STREET='ST', AVENUE='AVE', PLACE='PL', DRIVE='DR', ROAD='RD', EAST='E', WEST='W')
def lot(t): h, _, r = t.partition(' '); return (f"{h} {street(' '.join(SHORT.get(w, w) for w in r.split()))}" if h[:1].isdigit() else street(' '.join(SHORT.get(w, w) for w in t.split()))) if r else t.title()
main, extra = [], {} # the tax-lot address when it is one of the building's own, otherwise its first address point
for i, a in enumerate(A):
    o = own.get(i)
    if o: main.append(next((k for k, t in o if canon(t) == canon(a["a"] or "")), o[0][0]))
    else: main.append(-1); extra[i] = lot(a["a"] or "")
P = {}
for p, x, n in rows("places"):
    if not p["feature_name"] or p["facility_type"] == "5" or re.search(r"SHELTER|DHS |CORRECTION", p["feature_name"]): continue
    b = ix.get(int(float(p["bin"] or 0)), -1); t = place(p["feature_name"]); P.setdefault((t, b), [t, b, round(x), round(n)])
P = sorted(P.values()); YEAR = {1081150: 1878} # PLUTO gives 1910 for the cathedral's lot
out = dict(streets=names, count=cnt, hn=hn, b=bi, x=px, n=pn, main=main, extra=extra, places=P, bx=[round(a["x"]) for a in A], bn=[round(a["n"]) for a in A], cls="".join((a["cls"] or " ")[0] for a in A), year={ix[k]: v for k, v in YEAR.items()})
raw = json.dumps(out, separators=(",", ":"), ensure_ascii=False).encode(); (OUT / "find.bin").write_bytes(gzip.compress(raw, 9, mtime=0))
if (OUT / "search.json").exists(): (OUT / "search.json").unlink() # replaced by this index
print(f"streets {len(names)} addresses {len(hn)} unmatched {miss} places {len(P)} buildings without an address point {main.count(-1)} size {len(raw) / 1e6:.1f} MB, gz {(OUT / 'find.bin').stat().st_size / 1e3:.0f} kB")
print(names[::60]); print([q[0] for q in P[::330]]); print([extra[k] for k in list(extra)[:6]])
