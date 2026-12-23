"""Guggenheim Museum: plain blocks for walking round and clicking. src/guggenheim.js draws the museum, in the same frame: a uptown, b away from Fifth Avenue, from the middle of the rotunda."""
import numpy as np
MUSEUM = 256; C = np.array([2253.27, 3829.97]); X = np.array([np.cos(1.0718), np.sin(1.0718)]); Y = np.array([X[1], -X[0]])
def at(a, b): return C + np.asarray(a)[..., None] * X + np.asarray(b)[..., None] * Y
def disc(a, b, r, n=16): t = (np.arange(n) + .5) / n * 2 * np.pi; r = r / np.cos(np.pi / n) * .99; return at(a + np.cos(t) * r, b + np.sin(t) * r)
def rect(a0, a1, b0, b1): return at(np.array([a0, a1, a1, a0]), np.array([b0, b0, b1, b1]))
def prism(parts):
    V, I = [], []
    for q, y0, y1 in parts:
        s = np.roll(q, -1, 0); q = q if (q[:, 0] * s[:, 1] - s[:, 0] * q[:, 1]).sum() > 0 else q[::-1]; n, m = len(V), len(q); V += [(*p, y) for y in (y0, y1) for p in q]
        for i in range(m): j = (i + 1) % m; I += [n + i, n + j, n + j + m, n + i, n + j + m, n + i + m]
        for i in range(1, m - 1): I += [n + m, n + m + i, n + m + i + 1, n, n + i + 1, n + i]
    return np.array(V, "f8"), np.array(I)
def solid():
    G = 31; return prism([(disc(0, 0, 19.1, 24), 47, 55.5), (disc(0, 0, 17, 24), 40.5, 47), (disc(0, 0, 11, 12), 55.5, 58.5), (disc(-8.4, -10.3, 8.6, 20), 36.3, 40.5), (rect(-3, 33.5, -14.9, 4), 36.3, 40.5), (disc(33.5, -7.25, 7.65, 20), 36.3, 45.4), (rect(25.7, 41.3, -15, .5), 41.4, 43.1), (rect(8, 26, -10.2, 4), 40.5, 43.1),
        (disc(-8.4, -8.2, 6.3), G, 36.3), (disc(33.5, -7.25, 5.7), G, 36.3), (rect(-3, 28.6, -5.6, 4), G, 36.3), (rect(-14, 11.4, -2, 15), G, 41), (rect(-19.3, -8, .5, 16.2), G, 43.9), (rect(-8, 11.4, 4, 20), G, 50), (rect(5.2, 11.4, 11.1, 20), 50, 61.1), (rect(11.5, 17.1, -5.2, 4.2), 40, 61.1), (rect(11.4, 41.7, 4.1, 15.4), G, 73.4), (disc(-8.4, -10.3, 8.75, 20), G, 33.7), (disc(9.5, -12.2, 2.7, 12), G, 33.7), (disc(0, 0, 13, 20), G, 36.3)])
