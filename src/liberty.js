// Statue of Liberty. Figure: scan of a 19th-century bronze by jerryfisher, CC BY 4.0 (pipeline/liberty.mjs). Fort and pedestal: OpenStreetMap plan and tier heights, detail by hand.
// Local frame: origin at the centre of the pedestal on the ground, z towards the harbour mouth (the way she faces), y up. Published: pedestal top 46.94 m, torch 92.99 m above ground
import * as THREE from 'three/webgpu'; import { MeshoptDecoder as D } from 'meshoptimizer'; import { Fn, If, attribute, varying, positionLocal, normalLocal, vec2, vec3, float, mix, step, smoothstep, clamp, max, abs, dot, floor, fract, fwidth, sin, property, mx_noise_float } from 'three/tsl';
import { BASE, U } from './env.js'; import { Kit, taper, box } from './cathedral.js';
export const LIBERTY = 25951; export const LIBERTY_AT = [-4975.63, -6571.01]; const AT = LIBERTY_AT, G = 4.88, TH = .5766, TOP = 46.94, STONE = 0, DARK = 1, LAWN = 2, PAVE = 3, BRONZE = 4;
const FORT = [[-39.2, -3.1], [-47.9, 10.6], [-33.4, 19], [-35.8, 33.3], [-19.6, 34.2], [-17.7, 45.7], [-4.7, 38.2], [9.5, 47.1], [18.1, 33.3], [31.8, 35.5], [29.2, 20.1], [45.2, 17.4], [37.7, 3.9], [48.7, -12.5], [33.3, -20.4], [28.7, -43.7], [2.8, -38], [-9.3, -49.4], [-19.8, -33.2], [-35, -35], [-31.3, -19.7], [-47.5, -15.8]]
  .map(([e, n]) => { const x = e - .7, z = .3 - n; return [x * Math.cos(TH) - z * Math.sin(TH), x * Math.sin(TH) + z * Math.cos(TH)]; });
const side = i => (x, y, z) => [[x, y, z], [z, y, -x], [-x, y, -z], [-z, y, x]][i], sq = h => [-h, h, -h, h], W = side(0);
function stone() {
  const K = new Kit(), n = FORT.length, off = d => FORT.map((p, i) => { const l = Math.hypot(...p); return [p[0] * (1 + d / l), p[1] * (1 + d / l)]; }), ringWall = (A, y0, B, y1, k) => { for (let i = 0; i < n; i++) { const j = (i + 1) % n; K.quad([A[i][0], y0, A[i][1]], [A[j][0], y0, A[j][1]], [B[j][0], y1, B[j][1]], [B[i][0], y1, B[i][1]], k); } };
  const cap = (A, y, k) => { for (const t of THREE.ShapeUtils.triangulateShape(A.map(p => new THREE.Vector2(...p)), [])) { const [a, b, c] = t.map(i => [A[i][0], y, A[i][1]]); K.tri(a, b, c, k); } };
  // star fort: battered granite wall, projecting coping, a parapet and the lawn on its roof
  const w0 = off(.7), w1 = off(0), cp = off(.35), inn = off(-1.5), in2 = off(-6); ringWall(w0, -3, w1, 8.9, STONE); ringWall(w1, 8.9, cp, 9.05, STONE); ringWall(cp, 9.05, cp, 9.5, STONE); ringWall(cp, 9.5, w1, 9.6, STONE); ringWall(w1, 9.6, w1, 10.4, STONE); ringWall(w1, 10.4, inn, 10.4, STONE); ringWall(inn, 10.4, inn, 9.5, STONE); cap(inn, 9.5, PAVE); cap(in2, 9.56, LAWN);
  // terraces and stairs up to the pedestal
  taper(K, W, sq(20.6), 9, sq(19.9), 13.2, STONE); taper(K, W, sq(20.2), 13.2, sq(20.2), 13.7, STONE); taper(K, W, sq(19.9), 13.7, sq(19.9), 14.6, STONE); for (let i = 0; i < 9; i++) taper(K, W, sq(16.2 - i * .42), 14 + i * .44, sq(16.2 - i * .42), 14.44 + i * .44, STONE); box(K, W, -18.9, 18.9, 13.9, 14.65, -18.9, 18.9, PAVE);
  for (let s = 0; s < 4; s++) { const F = side(s); for (const x of [-3.2, 3.2]) box(K, F, x - .5, x + .5, 14.6, 18.6, 12, 16.6); box(K, F, -2.7, 2.7, 9.5, 13, 20.2, 20.9); box(K, F, -1.6, 1.6, 9.5, 12.6, 20.85, 20.98, BRONZE); }
  // pedestal: plinth, shield course, battered rusticated wall, loggia, cornice, balcony
  taper(K, W, sq(9.6), 17.9, sq(9.45), 19.4); taper(K, W, sq(9.15), 19.4, sq(8.95), 23.2); taper(K, W, sq(9.35), 23.2, sq(9.35), 23.7); taper(K, W, sq(8.95), 23.7, sq(8.9), 25.5); taper(K, W, sq(9.25), 25.5, sq(9.25), 25.95); taper(K, W, sq(8.45), 25.95, sq(8.1), 31);
  taper(K, W, sq(8.35), 31, sq(8.35), 31.5); taper(K, W, sq(5.7), 31.5, sq(5.7), 39, DARK); taper(K, W, sq(7.75), 39, sq(7.7), 40.6); taper(K, W, sq(7.95), 40.6, sq(7.95), 41); taper(K, W, sq(7.45), 41, sq(7.3), 44.3); taper(K, W, sq(7.7), 44.3, sq(8.2), 45); taper(K, W, sq(8.45), 45, sq(8.45), 45.5); taper(K, W, sq(6.4), 45.5, sq(6.3), TOP);
  for (let s = 0; s < 4; s++) { const F = side(s);
    for (let i = 0; i < 10; i++) { const x = -7.9 + i * 1.755; for (let k = 0; k < 10; k++) { const a = k * .62832, b = a + .62832, r = .62; K.tri(F(x, 24.6, 9.2), F(x + r * Math.cos(a), 24.6 + r * Math.sin(a), 9.06), F(x + r * Math.cos(b), 24.6 + r * Math.sin(b), 9.06)); K.quad(F(x + r * Math.cos(a), 24.6 + r * Math.sin(a), 9.06), F(x + r * Math.cos(a), 24.6 + r * Math.sin(a), 8.85), F(x + r * Math.cos(b), 24.6 + r * Math.sin(b), 8.85), F(x + r * Math.cos(b), 24.6 + r * Math.sin(b), 9.06)); } } // the shields meant for the states' arms
    for (const m of [-1, 1]) { const a = m > 0 ? [4.6, 7.95] : [-7.95, -4.6]; taper(K, F, [...a, 5.5, 7.95], 31.5, [m > 0 ? 4.6 : -7.75, m > 0 ? 7.75 : -4.6, 5.5, 7.75], 39); } // corner piers
    for (const x of [-2.55, 0, 2.55].flatMap(c => c ? [c * .6, ] : [])) { taper(K, F, [x - .52, x + .52, 6.65, 7.7], 31.5, [x - .46, x + .46, 6.7, 7.62], 37.6); box(K, F, x - .68, x + .68, 37.6, 38.1, 6.5, 7.8); } box(K, F, -4.7, 4.7, 38.1, 39.05, 5.6, 7.72); for (const c of [-3.07, 0, 3.07]) box(K, F, c - 1.05, c + 1.05, 31.5, 32.6, 6.9, 7.3); // loggia columns, lintel, balustrade
    for (const c of [-3.07, 0, 3.07]) { box(K, F, c - .55, c + .55, 32.6, 36.6, 5.6, 5.76, BRONZE); } box(K, F, -1.5, 1.5, 19.4, 22.7, 8.9, 9.3); box(K, F, -.95, .95, 19.4, 22, 9.2, 9.36, BRONZE);
    for (const y of [27.4, 29]) for (const x of [-4.4, 0, 4.4]) box(K, F, x - .32, x + .32, y, y + 1, 7.9, 8.36 - (y - 26) * .03, DARK);
    for (let i = 0; i < 23; i++) box(K, F, -7.7 + i * .7 - .17, -7.7 + i * .7 + .17, 44.35, 44.95, 7.3, 8.1); box(K, F, -8.4, 8.4, 46.35, 46.55, 8.1, 8.4); for (let i = 0; i < 25; i++) box(K, F, -8.2 + i * .683 - .1, -8.2 + i * .683 + .1, 45.5, 46.35, 8.15, 8.35); for (const x of [-8.2, 8.2]) box(K, F, x - .3, x + .3, 45.5, 46.75, 7.95, 8.5); }
  return K;
}
const flood = (P, n) => mix(float(.5), 1, smoothstep(-.9, .7, n.y.negate().add(abs(n.z).mul(.5)).add(n.x.mul(.25)))).mul(U.night);
function granite() {
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), k = varying(attribute('kind', 'float')), P = varying(positionLocal), n = varying(normalLocal), ro = property('float', 'lR'), em = property('vec3', 'lE'), is = v => abs(k.sub(v)).lessThan(.5);
  m.colorNode = Fn(() => {
    const c = vec3(.40, .355, .30).toVar(), h = select2(P, n), ch = mix(float(.75), .62, step(18, P.y)), row = floor(P.y.div(ch)), q = vec2(h.div(1.45).add(fract(row.mul(.5))), P.y.div(ch)), w = max(fwidth(q), vec2(1e-4)), g = abs(fract(q).sub(.5)), wallK = step(abs(n.y), .6), j = max(smoothstep(vec2(.5).sub(w).sub(.02), vec2(.5).sub(.012), g).x, smoothstep(vec2(.5).sub(w).sub(.035), vec2(.5).sub(.02), g).y).mul(smoothstep(.7, .15, max(w.x, w.y))).mul(wallK), b = fract(sin(dot(floor(q), vec2(12.9, 78.2))).mul(43758.5));
    c.mulAssign(mix(1, b.mul(.26).add(.87), smoothstep(1, .3, max(w.x, w.y)).mul(wallK)).mul(mx_noise_float(P.mul(.35)).mul(.13).add(1)).mul(mx_noise_float(P.mul(vec3(1.2, .07, 1.2))).mul(.16).add(.96)).mul(j.mul(.5).oneMinus())); ro.assign(.85);
    If(is(DARK), () => { c.assign(vec3(.05, .047, .043)); }); If(is(LAWN), () => { c.assign(mix(vec3(.060, .105, .026), vec3(.11, .14, .045), mx_noise_float(P.mul(.3)).mul(.5).add(.5))); ro.assign(1); }); If(is(PAVE), () => { c.assign(vec3(.30, .28, .255).mul(mx_noise_float(P.mul(.5)).mul(.12).add(1))); }); If(is(BRONZE), () => { c.assign(vec3(.075, .055, .035)); ro.assign(.5); });
    em.assign(c.mul(vec3(1, .86, .68)).mul(flood(P, n)).mul(smoothstep(9, 20, P.y).mul(.75).add(.12)).mul(1.1)); return c; })();
  m.roughnessNode = ro; m.emissiveNode = em; return m;
}
const select2 = (P, n) => mix(P.x, P.z, step(abs(n.z), abs(n.x)));
function copper() { // verdigris: pale where rain washes it, darker and browner in the folds; the flame is gold leaf
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), P = varying(positionLocal), nn = varying(normalLocal), o = varying(attribute('normal', 'vec4').w), ro = property('float', 'cR'), mt = property('float', 'cM'), em = property('vec3', 'cE');
  m.colorNode = Fn(() => {
    const n = nn.normalize(), wash = mx_noise_float(P.mul(vec3(1.3, .10, 1.3))).mul(.5).add(.5), blot = mx_noise_float(P.mul(.32)).mul(.5).add(.5), sheet = max(smoothstep(.47, .5, abs(fract(P.y.div(1.6)).sub(.5))), 0).mul(smoothstep(.12, .02, fwidth(P.y)));
    const c = mix(vec3(.175, .335, .270), vec3(.330, .520, .435), clamp(wash.mul(.6).add(blot.mul(.4)).add(n.y.mul(.22)), 0, 1)).toVar(); c.assign(mix(vec3(.075, .125, .10), c, smoothstep(.12, .72, o))); c.mulAssign(sheet.mul(.10).oneMinus()); ro.assign(.68); mt.assign(0);
    const flame = smoothstep(44.15, 44.25, P.y); c.assign(mix(c, vec3(.95, .62, .20), flame)); ro.assign(mix(ro, .30, flame)); mt.assign(flame.mul(.85));
    em.assign(mix(c.mul(vec3(.95, 1, .92)).mul(U.night).mul(mix(float(.10), 1.25, smoothstep(-.35, .95, n.y.mul(-.45).add(n.z.mul(.62)).add(n.x.mul(.45))))).mul(o.mul(o)).mul(mix(1.2, .85, smoothstep(0, 40, P.y))), vec3(1, .70, .30).mul(7).mul(U.night), flame)); return c; })();
  m.roughnessNode = ro; m.metalnessNode = mt; m.emissiveNode = em; m.aoNode = o.mul(.85).add(.15); return m;
}
export async function liberty(scene) {
  const R = new THREE.Group(); R.position.set(AT[0], G, -AT[1]); R.rotation.y = TH; R.name = 'liberty'; const K = stone(), base = K.raw(granite(), 'liberty pedestal'); R.add(base); scene.add(R);
  const buf = new Uint8Array(await (await fetch(BASE + 'tiles/liberty.bin')).arrayBuffer()), head = JSON.parse(new TextDecoder().decode(buf.subarray(0, 400))), mat = copper(); await D.ready; let at = 400;
  const L = head.lods.map(({ count, idx, len }) => { const cut = i => { const s = buf.subarray(at, at + len[i]); at += len[i]; return s; }, q = new Int16Array(count * 4), n = new Int8Array(count * 4), ix = new Uint32Array(idx); D.decodeVertexBuffer(new Uint8Array(q.buffer), count, 8, cut(0)); D.decodeVertexBuffer(new Uint8Array(n.buffer), count, 4, cut(1)); D.decodeIndexBuffer(new Uint8Array(ix.buffer), idx, 4, cut(2));
    const p = new Float32Array(count * 3); for (let i = 0; i < count; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = q[i * 4 + k] / 500; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 4, true)); g.setIndex(new THREE.BufferAttribute(ix, 1)); const m = new THREE.Mesh(g, mat); m.position.y = TOP; m.castShadow = m.receiveShadow = true; m.name = 'liberty figure'; R.add(m); return m; });
  const c = new THREE.Vector3(AT[0], 60, -AT[1]); return { group: R, lods: L, tip: G + TOP + 46.05, update(cam) { const near = cam.distanceTo(c) < 650; L[0].visible = near; L[1].visible = !near; base.castShadow = near; } };
}
