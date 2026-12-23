// The Winter Garden at Brookfield Place (Cesar Pelli, 1988): five barrel vaults of glass on steel arches, stepping up from the river front and down to a round apse.
// Steps, radii and heights are read from the city's 3D survey, whose own vaults are full of holes. Every vault is a half circle standing on the same level (SPRING, the podium's roof). Glazing bars follow photographs.
// Frame: s along the hall from the river (west) to the apse, c across it, y NAVD88 metres; the mesh stands at AT.
import { If, vec3, float, mix, step, smoothstep, fwidth, abs, dot, normalize, select, max, clamp, atan, length, mx_noise_float, cameraPosition, positionWorld } from 'three/tsl';
import { U } from './env.js'; import { Kit } from './cathedral.js'; import { useKit, quad, material } from './met.js'; import { mirrored } from './mirror.js'; import { pulse } from './pattern.js';
const AT = [-2510, -3925], A = [.8573, -.5148], B = [.5148, .8573], C0 = -4652.85, SPRING = 24.8, FOOT = 2.5, GLASS = 60, STEEL = 61, INNER = 62;
export const VAULTS = [[-161, -149.5, 15.4], [-149.5, -135, 18], [-135, -121.5, 15.6], [-121.5, -108, 12.8]], APSE = [-108, 10.6], mid = s => -2.35 + .0225 * (s + 161);
export const inWinter = (x, z) => { const s = x * A[0] - z * A[1], c = x * B[0] - z * B[1] - C0; return s > -165 && s < -96 && Math.abs(c + 2) < 18.6; }; // roof clutter does not belong on the glass
const at = (s, c, y) => { c += C0 + mid(s); return [s * A[0] + c * B[0] - AT[0], y, -(s * A[1] + c * B[1] - AT[1])]; }, dir = (s, c, y) => [s * A[0] + c * B[0], y, -(s * A[1] + c * B[1])], N = 30, arc = (r, i) => { const t = Math.PI * i / N; return [r * Math.cos(t), SPRING + r * Math.sin(t)]; };
function vault([s0, s1, r]) {
  for (let i = 0; i < N; i++) { const p = arc(r, i), q = arc(r, i + 1); quad(at(s0, ...p), at(s1, ...p), at(s1, ...q), at(s0, ...q), GLASS, dir(0, p[0] + q[0], p[1] + q[1] - 2 * SPRING)); }
  for (const m of [-1, 1]) quad(at(s0, m * r, FOOT), at(s1, m * r, FOOT), at(s1, m * r, SPRING), at(s0, m * r, SPRING), GLASS, dir(0, m, 0));
}
function face(s, r, k, out, r1 = 0) { // upright glass wall under an arch, or the ring between two arches
  for (let i = 0; i < N; i++) { const p = arc(r, i), q = arc(r, i + 1), a = r1 ? arc(r1, i) : [0, SPRING], b = r1 ? arc(r1, i + 1) : [0, SPRING]; quad(at(s, ...p), at(s, ...q), at(s, ...b), at(s, ...a), k, dir(out, 0, 0)); }
  if (!r1) quad(at(s, -r, FOOT), at(s, r, FOOT), at(s, r, SPRING), at(s, -r, SPRING), k, dir(out, 0, 0)); else for (const m of [-1, 1]) quad(at(s, m * r1, FOOT), at(s, m * r, FOOT), at(s, m * r, SPRING), at(s, m * r1, SPRING), k, dir(out, 0, 0));
}
function arch(s, r, w = .32, d = .22) { // steel arch rib standing a little proud of the glass
  const R = r + d; for (let i = 0; i < N; i++) { const p = arc(R, i), q = arc(R, i + 1), a = arc(r - .1, i), b = arc(r - .1, i + 1); quad(at(s - w, ...p), at(s + w, ...p), at(s + w, ...q), at(s - w, ...q), STEEL, dir(0, p[0], p[1] - SPRING + .01)); for (const m of [-1, 1]) quad(at(s + m * w, ...p), at(s + m * w, ...q), at(s + m * w, ...b), at(s + m * w, ...a), STEEL, dir(m, 0, 0)); }
  for (const m of [-1, 1]) { quad(at(s - w, m * R, FOOT), at(s + w, m * R, FOOT), at(s + w, m * R, SPRING), at(s - w, m * R, SPRING), STEEL, dir(0, m, 0)); for (const o of [-1, 1]) quad(at(s + o * w, m * R, FOOT), at(s + o * w, m * (r - .1), FOOT), at(s + o * w, m * (r - .1), SPRING), at(s + o * w, m * R, SPRING), STEEL, dir(o, 0, 0)); }
}
const finish = { kinds: ({ is, P, n, c, ro, em, mt }) => {
  const E = P.x.add(AT[0]), Nn = float(AT[1]).sub(P.z), W = positionWorld, s = E.mul(A[0]).add(Nn.mul(A[1])), x = E.mul(B[0]).add(Nn.mul(B[1])).sub(C0 - 2.35).sub(s.add(161).mul(.0225)), y = P.y, h = y.sub(SPRING), up = step(0, h), end = step(.7, abs(n.x.mul(A[0]).sub(n.z.mul(A[1])))), V = normalize(cameraPosition.sub(W)), line = (t, w) => pulse(t, float(0), float(w), clamp(fwidth(t), 1e-4, 1)), r = length(vec3(x, h, 0)), th = atan(h, x);
  const glazing = () => { const dome = step(APSE[0] + .05, s), across = select(dome.greaterThan(.5), atan(s.sub(APSE[0]), x).mul(APSE[1]), s), fan = max(line(r.div(1.95), .045), line(th.mul(8.913), .10)), box = max(line(x.div(1.55), .05), line(y.div(1.55), .05)), shell = max(line(across.div(1.55), .05), select(up.greaterThan(.5), line(th.mul(8.913), .06), line(y.div(1.55), .05))), main = max(line(across.div(4.65), .035), float(0)); return mix(max(shell, main), mix(box, fan, up), end).clamp(0, 1); };
  const pane = deep => { const bars = glazing(), F = float(.07).add(float(.93).mul(float(1).sub(abs(dot(V, n))).pow(5))), Rv = normalize(V.negate().add(n.mul(dot(V, n).mul(2)))), palms = smoothstep(15, 5, y).mul(mx_noise_float(vec3(x.mul(.55), y.mul(.28), s.mul(.3))).mul(.5).add(.5)), hall = mix(vec3(.050, .068, .064), vec3(.030, .050, .026), palms).mul(deep ? .7 : 1);
    c.assign(mix(hall, vec3(.20, .235, .225), bars)); ro.assign(mix(.10, .5, bars)); em.assign(mix(mirrored(W, n, Rv, max(fwidth(s), fwidth(y))).mul(F).add(vec3(1, .74, .46).mul(U.night).mul(mix(.62, .035, smoothstep(3, 30, y).pow(.55))).mul(palms.mul(-.72).add(1)).mul(mx_noise_float(P.mul(.33)).mul(.35).add(1))), vec3(1, .74, .46).mul(U.night).mul(.012), bars)); };
  If(is(GLASS), () => pane(false)); If(is(INNER), () => pane(true)); If(is(STEEL), () => { c.assign(vec3(.23, .265, .255)); ro.assign(.5); mt.assign(.15); em.assign(vec3(1, .74, .46).mul(U.night).mul(.02)); });
}, wash: () => vec3(0) };
export function winterGarden(scene) {
  const K = new Kit(); useKit(K); for (const v of VAULTS) vault(v); const [f, b] = [VAULTS[0], VAULTS[1]];
  face(f[0], f[2], GLASS, -1, 12.9); // river front: a ring of glass round the great window, which bows out over the plaza
  { const X = [-10.65, -7.75, -5.95, -3, 0, 3, 5.65, 7.75, 10.65], D = [0, 2.45, 2.6, 2.75, 2.85, 2.95, 3.05, 3.05, 0], T = [30, 30.2, 31.7, 33, 33.4, 33, 31.7, 30.2, 30], crown = x => SPRING - 2.4 + Math.sqrt(Math.max(0, 13 * 13 - x * x)), F = f[0];
    for (let k = 0; k < 8; k++) { const [a, b, da, db, ta, tb] = [X[k], X[k + 1], F - D[k], F - D[k + 1], T[k], T[k + 1]], o = dir(-1, (D[k] - D[k + 1]) / (b - a) * -1, 0); quad(at(da, a, FOOT), at(db, b, FOOT), at(db, b, tb), at(da, a, ta), INNER, o); quad(at(da, a, ta), at(db, b, tb), at(F, b, crown(b)), at(F, a, crown(a)), INNER, dir(-.6, 0, 1));
      quad(at(da - .12, a, ta - .25), at(db - .12, b, tb - .25), at(db - .12, b, tb + .1), at(da - .12, a, ta + .1), STEEL, o); quad(at(da - .12, a, ta + .1), at(db - .12, b, tb + .1), at(db, b, tb + .1), at(da, a, ta + .1), STEEL, [0, 1, 0]); if (k) quad(at(da - .1, a - .14, FOOT), at(da - .1, a + .14, FOOT), at(da - .1, a + .14, ta), at(da - .1, a - .14, ta), STEEL, dir(-1, 0, 0)); }
    for (const m of [-1, 1]) quad(at(F, m * 10.65, FOOT), at(F, m * 12.95, FOOT), at(F, m * 12.95, SPRING), at(F, m * 10.65, SPRING), GLASS, dir(-1, 0, 0)); face(F + .05, 12.95, GLASS, -1); }
  face(b[0], b[2], GLASS, -1, f[2] - .1); for (let i = 1; i < VAULTS.length; i++) face(VAULTS[i][1], VAULTS[i][2], GLASS, 1, (VAULTS[i + 1]?.[2] ?? APSE[1]) - .1); // steps between the vaults
  for (const [s0, s1, r] of VAULTS) { arch(s0 + .32, r); arch(s1 - .32, r); }
  { const [s, r] = APSE, M = 14, J = 9, p = (i, j) => { const a = Math.PI * i / M, e = Math.PI / 2 * j / J; return at(s + r * Math.sin(a) * Math.cos(e), r * Math.cos(a) * Math.cos(e), SPRING + r * Math.sin(e)); }; for (let i = 0; i < M; i++) { const a = Math.PI * (i + .5) / M, o = dir(Math.sin(a), Math.cos(a), 0); for (let j = 0; j < J; j++) quad(p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1), GLASS, [o[0], Math.tan(Math.PI / 2 * (j + .5) / J * .98), o[2]]); const q0 = p(i, 0), q1 = p(i + 1, 0); quad([q0[0], FOOT, q0[2]], [q1[0], FOOT, q1[2]], q1, q0, GLASS, o); } }
  const m = K.raw(material(finish), 'winter'); m.position.set(AT[0], 0, -AT[1]); m.updateMatrix(); m.matrixAutoUpdate = false; scene.add(m); return m;
}
