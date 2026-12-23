"""The loading screen's skyline: Manhattan seen from the Hudson, from the Battery (left) to the middle of Central Park, taken from the real buildings. -> public/load/*.svg (dark outlines, the same with lit windows)"""
import json, sys, numpy as np
from pathlib import Path
from config import *
A = json.loads((WORK / "buildings.json").read_text()); X = np.array([[a["x"], a["n"], a["g"] + a["h"], a["h"]] for a in A]); r = np.radians(29); along = X[:, 0] * np.sin(r) + X[:, 1] * np.cos(r); across = X[:, 0] * np.cos(r) - X[:, 1] * np.sin(r)
S0, S1, W, H, TOP = -6200, 4600, 1600, 300, 560; px = (S1 - S0) / W  # metres per unit sideways; heights are drawn 3.6 times larger so that the shapes read
Z = np.load(WORK / "buildings.npz"); V, vo = Z["V"], Z["vo"]; yy = lambda z: H - z / TOP * H
def line(sel, step):
    n = int(W / step); top = np.full(n, 8.0)
    for i in np.nonzero(sel)[0]:
        P = V[vo[i]:vo[i + 1]]; s = (P[:, 0] * np.sin(r) + P[:, 1] * np.cos(r) - S0) / px / step
        if A[i]["h"] < 60: a, b = int(max(0, s.min())), int(min(n - 1, s.max())); top[a:b + 1] = np.maximum(top[a:b + 1], P[:, 2].max()) if b >= a else top[a:b + 1]; continue
        for z in np.linspace(P[:, 2].min() + 10, P[:, 2].max() - .1, 24):  # towers keep their setbacks and spires
            q = s[P[:, 2] >= z]; c = (q.min() + q.max()) / 2; a, b = q.min(), q.max(); a, b = (c - .5, c + .5) if b - a < 1 else (a, b); a, b = int(max(0, round(a))), int(min(n, round(b))); top[a:max(b, a + 1)] = np.maximum(top[a:max(b, a + 1)], z)
    y = np.round(yy(top)); d = f"M0 {H}V{y[0]:.0f}"; x = 0
    for k in range(1, n):
        if y[k] != y[k - 1]: d += f"H{k * step:g}V{y[k]:.0f}"
    return d + f"H{W}V{H}Z", top
back, tb = line(np.ones(len(X), bool), 1); front, tf = line(across < np.interp(along, [-6100, -2000, 7300], [-60, -700, -900]), 2)
rng = np.random.default_rng(5); win = win2 = ""
for x in range(1, W - 1, 3):  # lit windows, only where a building really stands
    t, f = min(tb[x], tb[min(W - 1, x + 1)]), tf[min(len(tf) - 1, x // 2)]
    for y in range(int(yy(t)) + 4, H - 5, 4):
        k = rng.random()
        if k < .36 and y < yy(f) - 1: win += f"M{x} {y}h1.3"
        elif k < .13 and y > yy(f) + 4: win2 += f"M{x} {y}h1.2"
out = Path(sys.argv[1] if len(sys.argv) > 1 else "public/load"); out.mkdir(parents=True, exist_ok=True)
svg = lambda b: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="none">{b}</svg>'
(out / "night.svg").write_text(svg(f'<path d="{back}" fill="#1b2a42"/><path d="{front}" fill="#0b1322"/>'))
(out / "lit.svg").write_text(svg(f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a5580"/><stop offset=".55" stop-color="#3d3f63"/><stop offset="1" stop-color="#4d3a55"/></linearGradient></defs><path d="{back}" fill="url(#g)"/><path d="{win}" stroke="#ffd48a" stroke-width="1.7"/><path d="{front}" fill="#141a2b"/><path d="{win2}" stroke="#ffbf66" stroke-width="1.5"/>'))
print("outline", len(back), len(front), "windows", len(win), len(win2), "highest", round(float(tb.max())), "m")
