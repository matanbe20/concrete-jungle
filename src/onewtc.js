// One World Trade Center. The city's survey gives the square base, the square roof turned by 45 degrees and the platforms of the mast; what it lacks is built here:
// steel edges of the eight glass triangles, glass fins of the base, entrances, parapet, the ring on the roof and the open cages of the mast. Details follow photographs.
// Frame: x east, y NAVD88 metres, z south, round the middle of the surveyed outline.
import { If, vec2, vec3, float, mix, step, smoothstep, fract, floor, fwidth, abs, dot, normalize, select, max, min, exp, sin, clamp, cameraPosition, positionWorld } from 'three/tsl';
import { U } from './env.js'; import { Kit } from './cathedral.js'; import { useKit, Face, lathe, tri, quad, material } from './met.js'; import { word } from './row.js'; import { mirrored } from './mirror.js'; import { h1, pulse, sparkle } from './pattern.js';
export const ONE_WTC = 40838, WTC_AT = [-2324.62, -3933.70];
const PANE = 40, EDGE = 41, SLAT = 42, FIN = 43, MAST = 44, LOBBY = 45, PLINTH = 46, POLE = 47, GRATE = 48, CONE = 49, ROOF = 50, BEACON = 51, REDLAMP = 52, CANOPY = 53, LAMP = 54;
const UP = [0, 1, 0], DN = [0, -1, 0], TAU = Math.PI * 2;
// survey corners [east, north] and heights (survey height above its ground + 1.52)
const B = [[-42.2, -12.8], [-11.5, 41.4], [45.3, 9.2], [14.6, -45.0]].map(([e, n]) => [e, -n]), T = [[-26.9, 14.2], [15.5, 26.3], [30.2, -17.5], [-14.9, -28.3]].map(([e, n]) => [e, -n]);
const Y0 = 61.7, Y1 = 420.8, YR = 410.0, AX = [.165, .783]; export const MAST_Y = [460.8, 473.2, 486.0, 498.5, 510.8, 522.8, 532.1], TIP = 547.76;
const MR = [4.1, 3.6, 3.5, 3.3, 2.9, 2.4, 2.0], PR = [2.1, 1.85, 1.7, 1.55, 1.4, 1.25, 1.2];
// sides: West Street, Vesey Street, towards Greenwich Street, the plaza. [floor level, entrance width]
const SIDES = [[.5, 9.3], [1.1, 18.6], [2.2, 9.3], [2.7, 18.6]];
export const inOneWTC = (X, Z) => { const x = X - WTC_AT[0], z = Z + WTC_AT[1]; for (let i = 0; i < 4; i++) { const a = B[i], b = B[(i + 1) % 4]; if ((b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) < -1.5 * Math.hypot(b[0] - a[0], b[1] - a[1])) return false; } return true; };
let K;
const sub = (a, b) => a.map((v, i) => v - b[i]), cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], unit = v => { const l = Math.hypot(...v); return v.map(q => q / l); }, at = (p, d, s) => p.map((v, i) => v + d[i] * s);
const tube = (a, b, r, k = MAST, n = 4) => { const t = unit(sub(b, a)), X = unit(cross(t, Math.abs(t[1]) > .9 ? [1, 0, 0] : UP)), Y = cross(t, X), q = (p, i) => { const w = (i + .5) / n * TAU; return p.map((v, j) => v + (X[j] * Math.cos(w) + Y[j] * Math.sin(w)) * r); }; for (let i = 0; i < n; i++) { const w = (i + 1) / n * TAU; quad(q(a, i), q(a, i + 1), q(b, i + 1), q(b, i), k, X.map((v, j) => v * Math.cos(w) + Y[j] * Math.sin(w))); } };
// ---- the shaft: eight tall triangles, each framed by steel strips
function shaft() {
  const facet = (P, Q, R) => { let n = unit(cross(sub(Q, P), sub(R, P))); const m = [(P[0] + Q[0] + R[0]) / 3, 0, (P[2] + Q[2] + R[2]) / 3]; if (n[0] * m[0] + n[2] * m[2] < 0) n = n.map(v => -v); tri(P, Q, R, PANE, n);
    for (const [a, b, c, w] of [[P, Q, R, 1.5], [Q, R, P, .85], [R, P, Q, .85]]) { const d = unit(sub(b, a)); let i = cross(n, d); const s = sub(c, a); if (s[0] * i[0] + s[1] * i[1] + s[2] * i[2] < 0) i = i.map(v => -v); const o = p => at(p, n, .07); quad(o(a), o(b), o(at(b, i, w)), o(at(a, i, w)), EDGE, n); } };
  for (let i = 0; i < 4; i++) { const b0 = [B[i][0], Y0, B[i][1]], b1 = [B[(i + 1) % 4][0], Y0, B[(i + 1) % 4][1]], t0 = [T[i][0], Y1, T[i][1]], t1 = [T[(i + 1) % 4][0], Y1, T[(i + 1) % 4][1]]; facet(b0, b1, t0); facet(t0, t1, b1); }
  const c = T.reduce((s, p) => [s[0] + p[0] / 4, s[1] + p[1] / 4], [0, 0]), I = T.map(p => { const d = Math.hypot(p[0] - c[0], p[1] - c[1]); return [p[0] + (c[0] - p[0]) / d * 1.6, p[1] + (c[1] - p[1]) / d * 1.6]; });
  for (let i = 0; i < 4; i++) { const j = (i + 1) % 4, m = [c[0] - (I[i][0] + I[j][0]) / 2, 0, c[1] - (I[i][1] + I[j][1]) / 2]; quad([T[i][0], Y1, T[i][1]], [T[j][0], Y1, T[j][1]], [I[j][0], Y1, I[j][1]], [I[i][0], Y1, I[i][1]], EDGE, UP); quad([I[i][0], YR, I[i][1]], [I[j][0], YR, I[j][1]], [I[j][0], Y1, I[j][1]], [I[i][0], Y1, I[i][1]], EDGE, m); }
  quad(...I.map(p => [p[0], YR, p[1]]), ROOF, UP);
}
// ---- the base: slatted steel over concrete, folded glass fins in rows of 4 m, four glass-walled entrances
function base() {
  for (let i = 0; i < 4; i++) { const [g, W] = SIDES[i], f = new Face(B[(i + 1) % 4], B[i]), l = f.l, m = l / 2, rows = Math.round((Y0 - .35 - g - 2) / 4.02), H = (Y0 - .35 - g - 2) / rows, lo = Y0 - .35 - rows * H, top = Y0 - .35 - (rows - 3) * H, a = m - W / 2, b = m + W / 2, back = -1.7;
    f.flat(0, a, lo, top, 0, SLAT); f.flat(b, l, lo, top, 0, SLAT); f.flat(0, l, top, Y0, 0, SLAT); f.box(-.1, a, -1.5, lo, 0, .32, PLINTH); f.box(b, l + .1, -1.5, lo, 0, .32, PLINTH); f.box(0, l, Y0 - .3, Y0 + .05, 0, .5, EDGE);
    for (const u of [0, l]) f.box(u - .25, u + .25, lo, Y0, -.1, .3, EDGE);
    const n = Math.floor((l - .8) / 1.55), u0 = (l - n * 1.55) / 2;
    for (let r = 0; r < rows; r++) { const y0 = lo + r * H + .05, y1 = y0 + H - .1; for (let c = 0; c < n; c++) { const u = u0 + c * 1.55; if (y0 < top - .1 && u + 1.45 > a - .25 && u + .1 < b + .25) continue;
      const rd = u + .72 + .34 * Math.sin(c * .42 + r * .8 + i), d0 = r % 2 ? .74 : .40, d1 = r % 2 ? .40 : .74, k = FIN + ((c * 7 + r * 13) % 19) / 20, o = [f.N[0], 0, f.N[2]]; quad(f.p(u + .12, y0, .16), f.p(rd, y0, d0), f.p(rd, y1, d1), f.p(u + .12, y1, .16), k, o); quad(f.p(rd, y0, d0), f.p(u + 1.32, y0, .16), f.p(u + 1.32, y1, .16), f.p(rd, y1, d1), k, o); } }
    // entrance: recessed glass wall hung on cables, canopy on steel ribs, name, doors
    f.box(a - .02, a + .28, -1.5, top, back, .55, EDGE); f.box(b - .28, b + .02, -1.5, top, back, .55, EDGE); f.box(a, b, top - .3, top, back, .55, EDGE); f.flat(a, b, -1.5, g + .12, 0, PLINTH); quad(f.p(a, g + .12, back), f.p(b, g + .12, back), f.p(b, g + .12, .4), f.p(a, g + .12, .4), PLINTH, UP); f.flat(a, b, g, top, back, LOBBY);
    const Yc = g + 5.2, np = Math.round(W / 1.55), pw = (W - .56) / np; f.box(a + .28, b - .28, Yc - .35, Yc, back, back + .35, EDGE); quad(f.p(a - 1, Yc + .02, back), f.p(b + 1, Yc + .02, back), f.p(b + 1, Yc + .62, 4.4), f.p(a - 1, Yc + .62, 4.4), CANOPY, UP);
    for (let j = 0; j <= np; j++) { const u = a + .28 + j * pw, q = (y, d, s) => f.p(u + s * .07, y, d); for (const s of [-1, 1]) { quad(q(Yc - .32, back, s), q(Yc + .30, 4.3, s), q(Yc + .60, 4.3, s), q(Yc, back, s), EDGE, s < 0 ? f.L : f.T); } quad(q(Yc - .32, back, -1), q(Yc - .32, back, 1), q(Yc + .30, 4.3, 1), q(Yc + .30, 4.3, -1), EDGE, DN); if (j % 2 === 0) f.box(u - .03, u + .03, Yc - .2, Yc - .12, .5, 3.6, LAMP); }
    const h = W * .86 / 26.42; word(K, f, 'O N E   W O R L D   T R A D E   C E N T E R', m - W * .43, Yc + .55, h, back + .25, .06, EDGE + .5);
    for (let j = 1; j < 4; j++) f.box(a + W * j / 4 - .11, a + W * j / 4 + .11, g, Yc - .3, back, back + .4, EDGE); f.box(a, b, g + 2.75, g + 2.95, back, back + .3, EDGE); f.box(a, b, g, g + .16, back, back + .12, EDGE);
    const nd = Math.max(3, Math.round(W / 2.9)); for (let j = 0; j < nd; j++) { const u = a + W * (j + .5) / nd, p = f.p(u, 0, back + .55); lathe(p[0], p[2], [[.01, g + 2.72], [1.02, g + 2.72], [1.02, g + 2.95], [.01, g + 2.95]], 16, EDGE); tube([p[0], g, p[2]], [p[0], g + 2.7, p[2]], .05, EDGE); for (let q = 0; q < 8; q++) { const w = q / 8 * TAU + .2; tube([p[0] + Math.cos(w) * .98, g, p[2] + Math.sin(w) * .98], [p[0] + Math.cos(w) * .98, g + 2.7, p[2] + Math.sin(w) * .98], .03, EDGE); } }
  }
}
// ---- roof ring for communications gear, plant on the roof
function ring() {
  const N = 48, R = 20.95, p = (r, i, y) => { const w = i / N * TAU; return [AX[0] + Math.cos(w) * r, y, AX[1] + Math.sin(w) * r]; }, L = [418.5, 424.4, 430.5];
  for (const y of L) { for (const r of [R, R - 2.6]) for (let i = 0; i < N; i++) tube(p(r, i, y), p(r, i + 1, y), .13, MAST); lathe(AX[0], AX[1], [[R - 2.6, y + .02], [R, y + .02]], N, GRATE); for (let i = 0; i < N; i++) tube(p(R, i, y + 1.1), p(R, i + 1, y + 1.1), .035, MAST, 3); }
  for (let i = 0; i < N; i++) { const o = i % 2; tube(p(R, i, L[0]), p(R, i, L[2] + 1.1), .08); if (!o) { tube(p(R - 2.6, i, YR), p(R - 2.6, i, L[2]), .16); tube(p(R - 2.6, i, YR + 1), p(R, i, L[0]), .10); } for (let j = 0; j < 2; j++) tube(p(R, i, L[j + (o ? 1 : 0)]), p(R, i + 1, L[j + (o ? 0 : 1)]), .06, MAST, 3); }
  for (let i = 0; i < N; i += 3) { const w = (i + .5) / N * TAU, C = Math.cos(w), S = Math.sin(w), f = new Face([AX[0] + C * R + S * .5, AX[1] + S * R - C * .5], [AX[0] + C * R - S * .5, AX[1] + S * R + C * .5]); f.box(0, 1, 425.2 + (i % 2) * .8, 427.4 + (i % 2) * .8, -.2, .25, POLE + .6); }
  for (let i = 0; i < 12; i++) { const w = i / 12 * TAU, e = [AX[0] + Math.cos(w) * 2.4, 438 + (i % 3) * 4.5, AX[1] + Math.sin(w) * 2.4]; tube(p(R - 1.3, i * 4, L[2]), e, .055, MAST, 3); } // stays
  for (const [x, z, w, d, h] of [[-13, -4, 7, 5, 4.5], [11, -8, 6, 8, 5], [6, 11, 9, 4, 4], [-6, 12, 5, 5, 6], [15, 5, 4, 6, 3.5]]) { const f = new Face([x - w / 2, z + d / 2], [x + w / 2, z + d / 2]), k = new Face([x + w / 2, z - d / 2], [x - w / 2, z - d / 2]); f.box(0, w, YR, YR + h, -d, 0, ROOF); k.flat(0, w, YR, YR + h, 0, ROOF); }
}
// ---- the mast: perforated eight-sided pole, open cages round its platforms, pointed cap with the beacon
function mast() {
  const O = (r, i, y) => { const w = (i + .5) / 8 * TAU; return [AX[0] + Math.cos(w) * r, y, AX[1] + Math.sin(w) * r]; }, turn = (P, k, n = 8) => { for (let j = 0; j + 1 < P.length; j++) for (let i = 0; i < n; i++) { const w = (i + 1) / n * TAU, dy = P[j + 1][1] - P[j][1], dr = P[j + 1][0] - P[j][0]; quad(O(P[j][0], i, P[j][1]), O(P[j][0], i + 1, P[j][1]), O(P[j + 1][0], i + 1, P[j + 1][1]), O(P[j + 1][0], i, P[j + 1][1]), k, [Math.cos(w) * (dy + 1e-4), -dr, Math.sin(w) * (dy + 1e-4)]); } };
  turn([[2.9, YR], [2.8, 440], [2.3, MAST_Y[0] - 2]], POLE); for (let j = 0; j < 7; j++) turn([[PR[j], MAST_Y[j] - 2], [j < 6 ? (PR[j] + PR[j + 1]) / 2 : PR[j], j < 6 ? MAST_Y[j + 1] - 2 : 534.4]], POLE);
  for (let j = 0; j < 7; j++) { const y = MAST_Y[j], R = MR[j], r = PR[j], big = j < 5 ? 1 : j < 6 ? .74 : .5, t = j < 5 ? .13 : .10, V = [[r + .45, y - 3.7 * big], [R, y - 1.5 * big], [R, y + 1.5 * big], [r + .55, y + 3.5 * big]];
    for (let i = 0; i < 8; i++) { for (let q = 0; q < 4; q++) { tube(O(V[q][0], i, V[q][1]), O(V[q][0], i + 1, V[q][1]), t); if (q < 3) tube(O(V[q][0], i, V[q][1]), O(V[q + 1][0], i, V[q + 1][1]), t); } tube(O(r - .1, i, V[1][1]), O(R, i, V[1][1]), t * .8); tube(O(r - .1, i, V[2][1]), O(R, i, V[2][1]), t * .8); tube(O(r - .1, i, V[1][1]), O(R, i, V[2][1]), t * .5, MAST, 3);
      if (i % 2 || j > 4) tube(O(V[0][0], i, V[0][1]), O(R, i + 1, V[1][1]), t * .5, MAST, 3); tube(O(r + .62, i, V[3][1] + 1), O(r + .62, i + 1, V[3][1] + 1), .035, MAST, 3); tube(O(r + .55, i, V[3][1]), O(r + .62, i, V[3][1] + 1), .035, MAST, 3); tube(O(R, i, V[2][1] + 1), O(R, i + 1, V[2][1] + 1), .035, MAST, 3); tube(O(R, i, V[2][1]), O(R, i, V[2][1] + 1), .035, MAST, 3);
      const a = O(R - .55, i - .5, 0), w = i / 8 * TAU, C = Math.cos(w), S = Math.sin(w), f = new Face([a[0] + S * .34, a[2] - C * .34], [a[0] - S * .34, a[2] + C * .34]); if (j < 6) f.box(0, .68, y - .75 * big, y + .55 * big, -.25, .25, POLE + .6); const g = O(R - .1, i, V[1][1] - .1); lathe(g[0], g[2], [[.01, g[1] - .12], [.17, g[1]], [.01, g[1] + .12]], 5, LAMP + .5); }
    turn([[R, V[1][1] + .03], [R - .9, V[1][1] + .04]], GRATE); turn([[R, V[2][1] + .03], [R - .6, V[2][1] + .04]], GRATE); turn([[r + .55, V[3][1] + .03], [r, V[3][1] + .04]], GRATE);
    if (j < 6) { const y0 = V[3][1] + .8, y1 = MAST_Y[j + 1] - 3.9 * (j < 4 ? 1 : j < 5 ? .74 : .5); for (let y = y0; y < y1; y += .55) for (const i of [0, 4]) { const a = O(r + .42, i - .3, y), b = O(r + .42, i + .3, y); tube(a, b, .035, MAST, 3); } } }
  turn([[1.75, 534.3], [1.95, 534.9], [1.95, 535.7], [1.80, 536.0]], MAST); turn([[1.80, 536.0], [.36, 545.2]], CONE); turn([[.42, 545.2], [.42, 546.4], [.10, 546.7]], BEACON); tube([AX[0], 546.6, AX[1]], [AX[0], TIP, AX[1]], .035, MAST, 4);
  for (const y of [MAST_Y[2], MAST_Y[5]]) for (const i of [1, 5]) { const g = O(3.4, i, y + 1.9); lathe(g[0], g[2], [[.01, g[1] - .2], [.22, g[1]], [.01, g[1] + .2]], 6, REDLAMP); } for (let i = 0; i < 4; i++) { const p = T[i]; lathe(p[0] * .965, p[1] * .965, [[.01, Y1], [.26, Y1 + .3], [.01, Y1 + .6]], 6, REDLAMP); }
}
const finish = { kinds: ({ is, P, n, u, y, c, em, ro, mt, sd, px, near }) => {
  const V = normalize(positionWorld.sub(cameraPosition)), F = F0 => float(F0).add(float(1 - F0).mul(float(1).sub(abs(dot(V, n))).clamp(0, 1).pow(5))), sky = () => mirrored(positionWorld, n, V.sub(n.mul(dot(V, n).mul(2))), px);
  // vision glass: thin joints, louvred plant floors below the observatory, offices lit in runs along whole floors
  If(is(PANE), () => { const sy = y.sub(Y0).div(4.05), fw = clamp(fwidth(sy), 1e-4, 1), ux = u.div(1.52), jw = clamp(fwidth(ux), 1e-4, 1), line = pulse(sy, float(0), float(.055), fw), joint = pulse(ux, float(0), float(.045), jw), id = h1(vec2(floor(ux), floor(sy))), nr = smoothstep(.5, .1, max(fw, jw)), k = max(line.mul(.75), joint.mul(.55));
    const lv = step(346, y).mul(step(y, 371)), end = h1(vec2(floor(ux.mul(.5)), 3)).mul(5), slot = pulse(ux.mul(.5), float(.18), float(.62), jw.mul(.5)).mul(step(float(346).add(end), y)).mul(step(y, float(371).sub(end.mul(.5)))).mul(lv);
    const tint = vec3(.40, .52, .68).mul(mix(1, id.mul(.14).add(.93), nr)); c.assign(mix(tint.mul(.11), vec3(.030, .034, .040), slot)); ro.assign(.14);
    const pc = vec2(floor(u.div(3.04)), floor(sy)), pw = max(clamp(fwidth(u.div(3.04)), 1e-4, 9), fw), fl = h1(vec2(pc.y, 37)), on = step(mix(h1(pc.add(7)), fl, .55), .33).mul(mix(.2, 1, h1(pc.add(9)))), lit = mix(on.mul(.75), sparkle(pc.x, pc.y, pw, float(.37)).mul(.15), smoothstep(.5, 1.3, pw)).mul(k.oneMinus()).mul(slot.oneMinus()).mul(step(lv, .5));
    em.assign(sky().mul(mix(tint.mul(1.18), vec3(1), float(1).sub(abs(dot(V, n))).clamp(0, 1).pow(5))).mul(.66).mul(k.mul(.55).oneMinus()).mul(slot.mul(.86).oneMinus()).add(mix(vec3(1, .86, .66), vec3(1, .96, .88), fl).mul(lit).mul(U.night))); });
  If(is(EDGE), () => { const jt = pulse(y.div(4.05), float(0), float(.012), clamp(fwidth(y.div(4.05)), 1e-4, 1)); c.assign(vec3(.32, .335, .35).mul(jt.mul(.5).oneMinus())); ro.assign(.34); mt.assign(.75); em.assign(sky().mul(.17).add(select(sd.greaterThan(.3), vec3(.5, .52, .56).mul(U.night).mul(.5), vec3(0)))); });
  // base: horizontal stainless strips with dark gaps, lamps behind them at night
  const glow = mix(vec3(.10, .26, 1), vec3(.45, .62, 1), smoothstep(8, 58, y).mul(.6)).mul(smoothstep(64, 50, y).mul(.4).add(.6)).mul(U.night);
  If(is(SLAT), () => { const w = clamp(fwidth(y.div(.34)), 1e-4, 1), s = pulse(y.div(.34), float(0), float(.58), w), bay = pulse(u.div(1.55), float(0), float(.05), clamp(fwidth(u.div(1.55)), 1e-4, 1)); c.assign(mix(vec3(.018, .019, .021), vec3(.42, .43, .44), s).mul(bay.mul(.5).oneMinus())); ro.assign(.42); mt.assign(s.mul(.6)); em.assign(glow.mul(mix(.95, .16, s)).add(sky().mul(s).mul(.10))); });
  If(is(FIN), () => { const f = F(.10); c.assign(vec3(.055, .070, .075)); ro.assign(.12); em.assign(sky().mul(f.mul(.85).add(.26)).mul(vec3(.90, .97, 1)).mul(sd.mul(.16).add(.86)).add(glow.mul(sd.mul(.22).add(.26)))); });
  If(is(PLINTH), () => { const j = pulse(u.div(1.55), float(0), float(.01), clamp(fwidth(u.div(1.55)), 1e-4, 1)); c.assign(vec3(.30, .29, .275).mul(j.mul(.5).oneMinus())); ro.assign(.6); em.assign(c.mul(U.night).mul(vec3(.5, .6, 1)).mul(.10)); });
  // lobby seen through the cable-net wall: tall panels of coloured film
  If(is(LOBBY), () => { const q = u.div(.62), id = floor(q), a = h1(vec2(id, 5)), b = h1(vec2(id, 11)), jx = pulse(u.div(1.55), float(0), float(.016), clamp(fwidth(u.div(1.55)), 1e-4, 1)), jy = pulse(y.div(1.9), float(0), float(.014), clamp(fwidth(y.div(1.9)), 1e-4, 1)), film = mix(mix(vec3(.62, .80, .78), vec3(.40, .55, .95), step(.45, a)), mix(vec3(.55, .42, .92), vec3(.95, .82, .50), step(.55, b)), step(.72, a)), dark = pulse(q, float(.0), float(.22), clamp(fwidth(q), 1e-4, 1)), show = film.mul(dark.mul(.75).oneMinus()).mul(b.mul(.4).add(.7)); c.assign(show.mul(.10)); ro.assign(.08); em.assign(show.mul(mix(.16, .85, U.night)).add(sky().mul(F(.06)).mul(.9)).mul(jx.max(jy).mul(.6).oneMinus())); });
  If(is(CANOPY), () => { const j = pulse(u.div(1.5), float(0), float(.03), clamp(fwidth(u.div(1.5)), 1e-4, 1)); c.assign(vec3(.40, .44, .45).mul(j.mul(.4).oneMinus())); ro.assign(.2); em.assign(sky().mul(F(.06)).mul(.6).add(vec3(.55, .66, 1).mul(U.night).mul(.35))); });
  // mast paint; at night white lamps on the platforms light the steel
  const zone = fract(y.sub(MAST_Y[0]).div(12.4).add(.5)).sub(.5).abs(), wash = vec3(.86, .92, 1).mul(U.night).mul(exp(zone.mul(-5)).mul(.55).add(.10)).mul(smoothstep(432, 452, y).mul(.92).add(.08));
  If(is(MAST), () => { c.assign(vec3(.085, .090, .098)); ro.assign(.55); mt.assign(.25); em.assign(wash.mul(.42)); });
  If(is(POLE), () => { const gear = sd.greaterThan(.3), v = y.div(1.1), hy = pulse(v, float(.28), float(.74), clamp(fwidth(v), 1e-4, 1)), hx = pulse(u.div(.62).add(.5), float(.26), float(.74), clamp(fwidth(u.div(.62)), 1e-4, 1)); c.assign(select(gear, vec3(.03, .03, .033), vec3(.13, .135, .145).mul(hy.mul(hx).mul(.82).oneMinus()))); ro.assign(.5); mt.assign(.3); em.assign(select(gear, vec3(0), wash.mul(hy.mul(hx).mul(.8).oneMinus()).mul(.8))); });
  If(is(GRATE), () => { c.assign(vec3(.060, .063, .068)); ro.assign(.8); em.assign(wash.mul(.25)); });
  If(is(CONE), () => { const j = pulse(y.div(2.3), float(0), float(.03), clamp(fwidth(y.div(2.3)), 1e-4, 1)); c.assign(vec3(.50, .52, .54).mul(j.mul(.6).oneMinus())); ro.assign(.42); mt.assign(.55); em.assign(sky().mul(.10).add(vec3(.86, .92, 1).mul(U.night).mul(.55))); });
  If(is(ROOF), () => { c.assign(vec3(.22, .22, .22)); ro.assign(.9); });
  If(is(BEACON), () => { c.assign(vec3(.7)); em.assign(vec3(.92, .96, 1).mul(mix(.2, 9, U.night))); });
  If(is(REDLAMP), () => { c.assign(vec3(.25, .01, .01)); em.assign(vec3(1, .03, .02).mul(U.night).mul(smoothstep(-.4, .6, sin(U.time.mul(2.1))).mul(10).add(1))); });
  If(is(LAMP), () => { c.assign(vec3(.6)); em.assign(vec3(.88, .94, 1).mul(U.night).mul(select(sd.greaterThan(.3), 7, 2.6))); });

}, wash: () => vec3(0) };
export function oneWTC(scene) { K = new Kit(); useKit(K); shaft(); base(); ring(); mast(); const m = K.raw(material(finish), 'one wtc'); m.position.set(WTC_AT[0], 0, -WTC_AT[1]); m.updateMatrix(); m.matrixAutoUpdate = false; scene.add(m); return m; }
