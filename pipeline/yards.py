"""Hudson Yards: the terrain survey still has the open rail yard (2.8 m) where a platform has carried the Public Square since 2018, and Eleventh Avenue, which crosses it on a viaduct, sags into it too.
The square is set level with its surveyed neighbour, 15 Hudson Yards (9.14 m), and 33rd Street; the avenue runs straight between its surveyed ends. The western yard is still open today and stays low.
Frame: u along the streets (east), v along the avenues (north), round the middle of the Vessel."""
import numpy as np
C, M = np.array([-1393.9, 596.7]), np.array([[.87455, .48494], [-.48494, .87455]]); PLAZA = 9.4; VESSEL, LIFT, TOWER15 = 30684, 33288, 1089411
ease = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))
def level(x, y, z):
    x, y = np.asarray(x, "f8"), np.asarray(y, "f8")
    if x.ndim != 1: return z
    near = np.flatnonzero((np.abs(x - C[0]) < 260) & (np.abs(y - C[1]) < 260))
    if not len(near): return z
    u, v = ((np.column_stack([x[near], y[near]]) - C) @ M).T; z = np.array(z, "f8"); r = z[near]
    ave = np.interp(v, [-104, 118], [5.6, 9.6]); a = (u > -113) & (u < -78) & (v > -104) & (v < 118); r = np.where(a, np.maximum(r, ave), r)
    deck = (u >= -78) & (v < 112) & ((v > -50) & (u < 160) | (v > -94) & (u < 44)); h = PLAZA + (ave - PLAZA) * ease((-66 - u) / 12)  # meets the avenue
    n = ease((v - 98) / 14); h = h * (1 - n) + np.maximum(z[near], 7.4) * n; r = np.where(deck, np.maximum(r, h), r); z[near] = r; return z
def shed():
    """Outline of The Shed with the plaza its shell rolls over (OpenStreetMap)."""
    import json, shapely
    from config import RAW
    return shapely.Polygon(next(o["p"] for o in json.load(open(RAW / "yards_osm.json", encoding="utf8")) if o["id"] == 681503639)).buffer(0)
def feet():
    """What stops people at the Vessel: its five copper feet. The surveyed block is as wide as the top."""
    out = []
    for c in range(0, 10, 2):
        a = -np.pi / 2 - c * np.pi / 5; m = C + 7.2 * np.array([np.cos(a), np.sin(a)]); t = np.array([-np.sin(a), np.cos(a)]); d = np.array([np.cos(a), np.sin(a)]); out.append(([tuple(m + t * s * 1.7 + d * e * 1.9) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], PLAZA - 1, PLAZA + 3))
    return out
