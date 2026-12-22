// Crown of the Chrysler Building, modelled by hand over the city's survey: seven terraced arches on each side of a cross vault, triangular windows, eagles at the 61st floor and the needle.
// Local frame: origin on the tower's axis, y = height above sea level, x and z along its walls. The silhouette follows the surveyed model; tip 329.87 m (318.9 m above the street, as published)
import * as THREE from 'three/webgpu'; import { attribute, varying, positionLocal, float, vec3, mix, step, smoothstep, fract, fwidth, clamp, abs, max, select, hash, floor, dot } from 'three/tsl'; import { U } from './env.js'; import { Kit } from './cathedral.js';
export const CHRYSLER = 37507; export const CROWN_Y = 216.5; const AT = [870.53, 353.68], TH = 1.0638, STEEL = 0, GLASS = 1, BRICK = 2, RIB = 3, B0 = CROWN_Y - .1;
// half depth of the arch's face from the axis, half width, height where it starts to curve, height of the curve
const ARCH = [[10.9, 9.9, 230, 13], [9.75, 8.85, 237.5, 13.6], [8.55, 7.75, 245.3, 14], [7.25, 6.55, 253.3, 14], [5.9, 5.3, 261.4, 13.8], [4.5, 4, 269.8, 13.4], [3.15, 2.75, 278.4, 12.8]], SEG = 40, WIN = [9, 11, 11, 9, 9, 7, 5];
const side = i => (x, y, z) => [[x, y, z], [z, y, -x], [-x, y, -z], [-z, y, x]][i];
const pt = ([, w, s, h], t, k = 1) => [w * k * Math.cos(t), s + (h - w * (1 - k)) * Math.max(0, Math.sin(t))]; // t = 0..pi over the arch; k < 1: a parallel arch inside it
function build() {
  const K = new Kit(), tri = (a, b, c, k, o) => { const u = b.map((v, i) => v - a[i]), v = c.map((q, i) => q - a[i]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; n[0] * o[0] + n[1] * o[1] + n[2] * o[2] >= 0 ? K.tri(a, b, c, k) : K.tri(a, c, b, k); }, quad = (a, b, c, d, k, o) => { tri(a, b, c, k, o); tri(a, c, d, k, o); };
  // radius at which a ray from (0, cy) at angle t leaves an arch
  const reach = (A, cy, t) => { let r = 0; const [, w, s, h] = A; for (let q = .02; q < 40; q += .04) { const x = Math.cos(t) * q, y = cy + Math.sin(t) * q; if (Math.abs(x) > w || (y > s && (x / w) ** 2 + ((y - s) / h) ** 2 > 1)) break; r = q; } return r; };
  for (let s = 0; s < 4; s++) {
    const F = side(s), O = F(0, 0, 1), dir = (x, y) => F(x, y, 0);
    ARCH.forEach((A, j) => {
      const [D, w, sp, h] = A, y0 = Math.max(B0, sp - 13), rim = .55 - j * .045, face = D - .22, k0 = 1 - rim / w, L = (t, k, z) => { const p = pt(A, t, k); return F(p[0], p[1], z); };
      for (let i = 0; i < SEG; i++) { const a = i / SEG * Math.PI, b = (i + 1) / SEG * Math.PI, m = (a + b) / 2, up = dir(Math.cos(m) / w, Math.sin(m) / h);
        tri(F(0, sp, face), L(a, k0, face), L(b, k0, face), j ? STEEL : BRICK, O); // recessed face, raised rim, vault running back to the axis
        quad(L(a, k0, D), L(b, k0, D), L(b, 1, D), L(a, 1, D), RIB, O); quad(L(a, k0, face), L(b, k0, face), L(b, k0, D), L(a, k0, D), RIB, up.map(v => -v)); quad(L(a, 1, D), L(b, 1, D), L(b, 1, 0), L(a, 1, 0), STEEL, up); }
      quad(F(-w * k0, y0, face), F(w * k0, y0, face), F(w * k0, sp, face), F(-w * k0, sp, face), j ? STEEL : BRICK, O);
      for (const f of [-1, 1]) { quad(F(f * w * k0, y0, D), F(f * w, y0, D), F(f * w, sp, D), F(f * w * k0, sp, D), RIB, O); quad(F(f * w, y0, D), F(f * w, sp, D), F(f * w, sp, 0), F(f * w, y0, 0), STEEL, dir(f, 0)); quad(F(f * w * k0, y0, face), F(f * w * k0, sp, face), F(f * w * k0, sp, D), F(f * w * k0, y0, D), RIB, dir(-f, 0)); }
      // sunburst: triangular windows between this arch and the one in front of it, with a raised rib between each pair
      const front = j ? ARCH[j - 1] : [0, w * .70, sp, h * .70], cy = front[2] + (j ? 1.5 : 0), n = WIN[j], z = face + .05, P = (t, r, q) => F(Math.cos(t) * r, cy + Math.sin(t) * r, q), span = j ? 2.35 : Math.PI, t0 = (Math.PI - span) / 2, dt = span / n;
      for (let i = 0; i < n; i++) { const t = t0 + (i + .5) * dt, r0 = j ? reach(front, cy, t) : reach(front, cy, t), r1 = reach(A, cy, t) - rim, c = r1 - r0; if (c < .7) continue; const lo = r0 + c * .16, hi = r0 + c * .86, g = Math.min(dt * .34, c * .42 / lo);
        tri(P(t - g, lo, z), P(t + g, lo, z), P(t, hi, z), GLASS, O); const f = .11, e = z + .10; // raised frame round the glass
        const o3 = [P(t - g - f * 1.7 / lo, lo - f, e), P(t + g + f * 1.7 / lo, lo - f, e), P(t, hi + f * 3, e)], i3 = [P(t - g, lo, e), P(t + g, lo, e), P(t, hi, e)]; for (let q = 0; q < 3; q++) quad(o3[q], o3[(q + 1) % 3], i3[(q + 1) % 3], i3[q], RIB, O);
        if (i < n - 1) { const u = t + dt / 2, a0 = reach(front, cy, u), a1 = reach(A, cy, u) - rim, d = .07; if (a1 - a0 > .6) { const a = P(u - d / a0, a0, z), b = P(u + d / a0, a0, z), c0 = P(u, a0, z + .16), x = P(u, a1, z + .16), y = P(u, a1, z); quad(a, c0, x, y, RIB, P(u - 1, 1, 1).map((v, i) => v - P(u, 1, 1)[i] + O[i])); quad(b, c0, x, y, RIB, P(u + 1, 1, 1).map((v, i) => v - P(u, 1, 1)[i] + O[i])); } } }
      if (!j) { // brick bays with their windows inside the first arch, and its steel inner rim
        for (let i = 0; i < SEG; i++) { const a = i / SEG * Math.PI, b = (i + 1) / SEG * Math.PI, q = (t, k) => { const p = pt([0, w * .70, sp, h * .70], t, k); return F(p[0], p[1], D - .05); }; quad(q(a, .95), q(b, .95), q(b, 1), q(a, 1), RIB, O); quad(L(a, k0, z - .02), L(b, k0, z - .02), F(...pt(front, b), z - .02), F(...pt(front, a), z - .02), STEEL, O); }
        for (const f of [-1, 1]) { quad(F(f * w * .665, y0, D - .05), F(f * w * .70, y0, D - .05), F(f * w * .70, sp, D - .05), F(f * w * .665, sp, D - .05), RIB, O); quad(F(f * w * .70, y0, z - .02), F(f * w * k0, y0, z - .02), F(f * w * k0, sp, z - .02), F(f * w * .70, sp, z - .02), STEEL, O); }
        for (let c = -3; c <= 3; c++) for (let r = 0; r < 6; r++) { const x = c * 1.72, y = B0 + 1.4 + r * 3.45, t = y + 2.05; if ((x + .55 * Math.sign(c)) ** 2 / (w * .64) ** 2 + Math.max(0, (t - sp) / (h * .62)) ** 2 > 1) continue; quad(F(x - .55, y, z), F(x + .55, y, z), F(x + .55, t, z), F(x - .55, t, z), GLASS, O); } }
    });
    // eagles: a pair at each corner of the setback, one looking out along each wall
    for (const f of [-1, 1]) { const x = f * 11.35, ring = [[10.6, 1.0, .62, .55], [12.6, 1.25, .60, .62], [13.6, 1.55, .42, .45], [14.3, 1.75, .46, .46], [14.75, 1.65, .30, .32], [15.35, 1.25, .05, .06]].map(([z, y, a, b]) => [[x - a, y - b, z], [x + a, y - b, z], [x + a * .7, y + b, z], [x - a * .7, y + b, z]].map(([p, q, r]) => F(p, CROWN_Y + q, r)));
      for (let i = 0; i + 1 < ring.length; i++) for (let q = 0; q < 4; q++) { const n = (q + 1) % 4; quad(ring[i][q], ring[i][n], ring[i + 1][n], ring[i + 1][q], RIB, [[0, -1, 0], dir(1, 0), [0, 1, 0], dir(-1, 0)][q]); }
      for (const g of [-1, 1]) { const W = [[x + g * .5, 1.5, 11], [x + g * 1.25, 2.1, 11.2], [x + g * .95, 1.2, 12.9], [x + g * .5, 1.2, 12.9]].map(([p, q, r]) => F(p, CROWN_Y + q, r)); quad(...W, RIB, [0, 1, 0]); quad(...W, RIB, [0, -1, 0]); } }
    { const h = 10.25; quad(F(-h, B0, h), F(h, B0, h), F(h, 230, h), F(-h, 230, h), STEEL, O); quad(F(-h, 230, h), F(h, 230, h), F(8.6, 234, 8.6), F(-8.6, 234, 8.6), STEEL, F(0, 1, 1)); }
  }
  // needle: ribbed steel tapering from the top vault
  const N = 16, R = [[287.5, 2.5], [291.5, 2.05], [295, 1.35], [300, .92], [308, .58], [318, .32], [326, .15], [329.87, .02]], c = (i, r) => { const a = i / N * Math.PI * 2, q = r * (i % 2 ? .82 : 1); return [q * Math.cos(a), q * Math.sin(a)]; };
  for (let l = 0; l + 1 < R.length; l++) for (let i = 0; i < N; i++) { const [y, r] = R[l], [Y, s] = R[l + 1], a = c(i, r), b = c(i + 1, r), A = c(i, s), B = c(i + 1, s), m = (i + .5) / N * Math.PI * 2; quad([a[0], y, a[1]], [b[0], y, b[1]], [B[0], Y, B[1]], [A[0], Y, A[1]], RIB, [Math.cos(m), .1, Math.sin(m)]); }
  return K;
}
export function chrysler(scene) {
  const m = new THREE.MeshStandardNodeMaterial(), k = varying(attribute('kind', 'float'), 'cK'), P = varying(positionLocal, 'cP'), is = v => step(abs(k.sub(v)), .4), glass = is(GLASS), brick = is(BRICK), rib = is(RIB);
  // riveted sheets: thin dark seams, each sheet a slightly different sheen
  const q = max(abs(P.x), abs(P.z)).div(1.15), v = P.y.div(1.7), seam = (x, w) => { const a = clamp(fwidth(x), .001, 1), f = abs(fract(x).sub(.5)); return smoothstep(float(.5).sub(float(w).add(a)), float(.5), f).mul(smoothstep(.8, .2, a)); }, s = max(seam(q, .02), seam(v, .015)).mul(rib.oneMinus()), id = hash(floor(q).add(floor(v).mul(57)).add(500)), steel = vec3(.70, .71, .725).mul(mix(.90, 1.04, id)).mul(s.mul(.45).oneMinus()).mul(mix(1, 1.12, rib));
  m.colorNode = mix(mix(steel, vec3(.50, .49, .47), brick), vec3(.022, .026, .032), glass); m.metalnessNode = mix(mix(float(.82), 0, brick), 0, glass); m.roughnessNode = mix(mix(mix(float(.30), .42, id), .85, brick), .12, glass); m.side = THREE.DoubleSide;
  m.emissiveNode = glass.mul(smoothstep(222, 236, P.y)).mul(vec3(1, .93, .80)).mul(1.7).add(steel.mul(vec3(1, .90, .74)).mul(glass.oneMinus()).mul(brick.oneMinus()).mul(.10)).mul(U.night);
  const M = build().raw(m, 'chrysler crown'); M.position.set(AT[0], 0, -AT[1]); M.rotation.y = TH; M.updateMatrix(); M.matrixAutoUpdate = false; scene.add(M); return M;
}
