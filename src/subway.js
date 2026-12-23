// Subway stairs in the pavement: a real opening (cut by pipeline/build_tiles.py) with steps going down to a tiled landing, granite kerb, dark green railing, globe lamps, station sign with its lines.
// Places: MTA entrance list and OpenStreetMap (pipeline/subway.py). One design for all; the landing is a stub, stations are not modelled. Local frame: x down the stairs from the top step, y up from the pavement, z to the side.
import * as THREE from 'three/webgpu'; import { attribute, varying, vec2, vec3, float, mix, step, smoothstep, fract, floor, abs, max, select, positionGeometry, positionWorld, normalGeometry, texture, instancedBufferAttribute, mx_noise_float, uv, fwidth } from 'three/tsl';
import { Shape } from './hudson.js'; import { U } from './env.js'; import { picture } from './picture.js'; import { skyVis } from './sky_occ.js';
const LEN = 5, HW = .875, RIM = .24, N = 22, RISE = .175, RUN = .285, DEEP = N * RISE, FOOT = N * RUN, END = 11, TOP = .12, BASE = import.meta.env.BASE_URL, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const GRANITE = [.035, .035, .038], GREEN = [.012, .062, .045], STEEL = [.45, .45, .45], CONC = [.27, .265, .25], YELLOW = [.62, .42, .03], TREAD = [.13, .13, .13], TILE = [.62, .61, .57, 2], CEIL = [.34, .33, .31], LIGHT = [1, .97, .88, 1], GLOBE = [.93, .90, .80, 3], TOPG = [.03, .30, .13, 4];
// above the pavement; sheared along the slope of the street
function upper(near) {
  const S = new Shape(), o = HW + RIM, post = (x, z, h) => { S.box(x - .055, x + .055, .26, h, z - .055, z + .055, GREEN); if (near) S.box(x - .085, x + .085, .26, .42, z - .085, z + .085, GREEN); };
  S.box(-.55, 0, -.4, TOP, -o, o, CONC, CONC); S.box(-.56, -.44, .0, TOP + .004, -o - .004, o + .004, YELLOW); // raised step that keeps rain water out
  for (const s of [-1, 1]) { S.box(-.12, LEN + RIM, -.2, .28, s > 0 ? HW : -o, s > 0 ? o : -HW, GRANITE); { const w = s * (HW - .004); S.quad([0, -1.15, w], [LEN, -1.15, w], [LEN, -.2, w], [0, -.2, w], TILE); } const z = s * (HW + RIM / 2), M = 4; for (let i = 0; i <= M; i++) post(i * LEN / M + (i ? 0 : .02), z, 1.3); S.box(0, LEN, 1.2, 1.27, z - .035, z + .035, GREEN); S.box(0, LEN, .4, .45, z - .02, z + .02, GREEN); if (near) for (let x = .13; x < LEN; x += .125) S.box(x - .009, x + .009, .45, 1.2, z - .009, z + .009, GREEN); else for (let x = .3; x < LEN; x += .42) S.box(x - .02, x + .02, .45, 1.2, z - .012, z + .012, GREEN); }
  S.box(LEN, LEN + RIM, -.9, .28, -HW, HW, GRANITE); S.quad([LEN - .012, -.9, HW], [LEN - .012, -.9, -HW], [LEN - .012, -.76, -HW], [LEN - .012, -.76, HW], YELLOW); for (const z of [-o + .12, o - .12]) S.box(LEN + .02, LEN + .14, .26, 2.42, z - .06, z + .06, GREEN); // frame that carries the sign
  S.box(LEN + .02, LEN + .14, 1.38, 1.5, -o, o, GREEN); S.box(LEN + .02, LEN + .14, 2.36, 2.44, -o, o, GREEN); S.box(LEN + .03, LEN + .13, .42, 1.38, -HW, HW, GRANITE); S.box(LEN + .04, LEN + .12, 1.5, 2.36, -HW, HW, [.05, .05, .05]);
  if (near) for (const s of [-1, 1]) { const z = s * (HW - .09), sl = -RISE / RUN, y = x => TOP + .92 + sl * x; S.tube([.0, TOP, z], [0, TOP + .86, z], .02, .02, 6, STEEL); S.tube([0, TOP + .86, z], [.12, y(.12), z], .02, .02, 6, STEEL); S.tube([.12, y(.12), z], [FOOT, y(FOOT), z], .02, .02, 6, STEEL); }
  return S.geo();
}
// the well below; level
function lower() {
  const S = new Shape(), W = (x, y0, y1, k) => S.quad([x, y0, HW], [x, y0, -HW], [x, y1, -HW], [x, y1, HW], k), roof = x => -.62 - (Math.min(x, FOOT + .4) - LEN) * .54;
  for (let i = 0; i < N; i++) { const x = i * RUN, y = TOP - i * RISE, y2 = y - RISE; S.quad([x, y2, HW], [x, y2, -HW], [x, y, -HW], [x, y, HW], TREAD); S.quad([x, y2, HW], [x + RUN, y2, HW], [x + RUN, y2, -HW], [x, y2, -HW], TREAD); S.quad([x + RUN - .05, y2 + .003, HW], [x + RUN, y2 + .003, HW], [x + RUN, y2 + .003, -HW], [x + RUN - .05, y2 + .003, -HW], i === N - 1 || !i ? YELLOW : [.24, .235, .22]); }
  const f = TOP - DEEP; S.quad([FOOT, f, HW], [END, f, HW], [END, f, -HW], [FOOT, f, -HW], [.20, .195, .185]);
  for (const s of [-1, 1]) { const z = s * HW, P = [[0, TOP - RISE], [FOOT, f], [END, f], [END, roof(END)], [FOOT + .4, roof(END)], [LEN, roof(LEN)], [LEN, -.55], [.6, -.55], [0, TOP - RISE - .02]]; const c = P.map(p => new THREE.Vector2(...p)); for (const t of THREE.ShapeUtils.triangulateShape(c, [])) { const q = t.map(i => [P[i][0], P[i][1], z]); s > 0 ? S.tri(q[0], q[2], q[1], TILE) : S.tri(q[0], q[1], q[2], TILE); } }
  S.quad([LEN, roof(LEN), HW], [LEN, roof(LEN), -HW], [FOOT + .4, roof(END), -HW], [FOOT + .4, roof(END), HW], CEIL); S.quad([FOOT + .4, roof(END), HW], [FOOT + .4, roof(END), -HW], [END, roof(END), -HW], [END, roof(END), HW], CEIL);
  W(END, f, roof(END), TILE); S.box(FOOT + .7, END - .8, roof(END) - .07, roof(END) - .01, -.09, .09, LIGHT); S.box(LEN + .5, LEN + .62, roof(LEN + .5) - .08, roof(LEN + .5) + .1, -.55, .55, LIGHT);
  for (let i = 0; i < 11; i++) { const z = -HW + .08 + i * .16; S.tube([END - .35, f, z], [END - .35, f + 2.15, z], .013, .013, 5, [.10, .10, .10], false); } for (const y of [.12, 1.1, 2.1]) S.box(END - .37, END - .33, f + y, f + y + .05, -HW, HW, [.10, .10, .10]); // gate at the end of the landing
  return S.geo();
}
function lamp() { const S = new Shape(), Y = (r0, r1, a, b, n, k) => S.tube([0, a, 0], [0, b, 0], r0, r1, n, k); Y(.075, .06, 1.1, 1.3, 8, GREEN); Y(.05, .045, 1.3, 2.35, 8, GREEN); Y(.06, .1, 2.35, 2.47, 8, GREEN); for (let i = 0; i < 6; i++) { const a = -1.35 + i * 2.75 / 6, b = a + 2.75 / 6; Y(.2 * Math.cos(a), .2 * Math.max(.02, Math.cos(b)), 2.66 + .2 * Math.sin(a), 2.66 + .2 * Math.sin(b), 14, a >= -.02 ? TOPG : GLOBE); } return S.geo(); }
function material(deep) {
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), t = varying(attribute('tint', 'vec4'), 'st'), is = v => abs(t.w.sub(v)).lessThan(.5), P = varying(positionGeometry, 'sp'), W = positionWorld, d = varying(attribute('depth', 'float'), 'sd'), n = mx_noise_float(W.mul(1.7)).mul(.16).add(1);
  const a = mix(P.x, P.z, step(.5, abs(varying(normalGeometry, 'sn').x))), q = vec2(a.div(.152), P.y.div(.076)), b = vec2(q.x.add(floor(q.y).mul(.5)), q.y), w = fwidth(q), j = max(smoothstep(vec2(.46), vec2(.49), abs(fract(b).sub(.5))).x, smoothstep(vec2(.43), vec2(.48), abs(fract(b).sub(.5))).y).mul(smoothstep(.6, .15, max(w.x, w.y))), band = step(-2.42, P.y).mul(step(P.y, -2.18)), tile = mix(mix(t.rgb, vec3(.05, .16, .30), band), vec3(.22, .215, .2), j.mul(.8));
  const col = select(is(2), tile.mul(n), t.rgb.mul(n)), under = deep ? smoothstep(.1, -1.7, d) : float(0), below = deep ? smoothstep(-.6, -2.6, d) : float(0); m.colorNode = col.mul(mix(1, .22, under)); m.roughnessNode = select(is(2), float(.25), select(is(1), float(.4), float(.55))); m.metalness = 0;
  m.emissiveNode = select(is(1), t.rgb.mul(3.2), select(is(3), t.rgb.mul(U.night).mul(5), select(is(4), t.rgb.mul(U.night).mul(1.6), col.mul(vec3(1, .95, .82)).mul(mix(below.mul(.42), below.mul(.55).add(.02), U.night))))); m.aoNode = deep ? mix(skyVis(float(1.5), 0), .25, under) : skyVis(float(1.5), 0); return m;
}
const deepen = g => { const p = g.attributes.position, d = new Float32Array(p.count); for (let i = 0; i < p.count; i++) d[i] = p.getY(i); g.setAttribute('depth', new THREE.BufferAttribute(d, 1)); return g; };
export class Subway {
  constructor(scene, tiles) { this.scene = scene; this.tiles = tiles; this.S = []; this.at = new THREE.Vector3(1e9, 0, 0); this.sig = ''; }
  async init() {
    const [j, t] = await Promise.all([fetch(BASE + 'tiles/subway.json').then(r => r.json()), picture(BASE + 'tiles/subway.webp')]); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; this.names = j.names;
    this.S = j.s.map(([x, n, dx, dn, w, h0, h1, side, k]) => { const s = { x, z: -n, c: dx, s: -dn, w, y: h0, slope: (h1 - h0) / LEN, side, k, sx: w / 1.75 }; s.M = this.matrix(s, 0); s.H = this.matrix(s, s.slope); return s; });
    const mat = material(false), deep = material(true), I = (g, m, n, name, shadow) => { const q = new THREE.InstancedMesh(deepen(g), m, n); q.name = 'subway ' + name; q.count = 0; q.frustumCulled = false; q.castShadow = shadow; q.receiveShadow = true; this.scene.add(q); return q; };
    this.near = I(upper(true), mat, 40, 'railing', true); this.far = I(upper(false), mat, 260, 'railing far', false); this.well = I(lower(), deep, 90, 'stairs', false); this.lamps = I(lamp(), mat, 600, 'lamps', false);
    // signs: both faces, over the far end of the opening, and a name tablet on the landing
    const g = new THREE.BufferGeometry(), P = [], V = [], face = (x, y0, y1, w, f) => { const a = [x, y0, -w * f], b = [x, y0, w * f], c = [x, y1, w * f], d = [x, y1, -w * f]; P.push(...a, ...b, ...c, ...a, ...c, ...d); V.push(0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1); }; face(LEN + .025, .44, 1.33, HW - .01, 1); face(LEN + .135, .44, 1.33, HW - .01, -1); face(LEN + .035, 1.53, 2.33, HW - .03, 1); face(LEN + .125, 1.53, 2.33, HW - .03, -1);
    g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(V, 2)); g.computeVertexNormals(); this.cell = new THREE.InstancedBufferAttribute(new Float32Array(260 * 2), 2);
    const sm = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), c = instancedBufferAttribute(this.cell), q = uv(), map = texture(t, vec2(c.x.add(q.x.mul(.985).add(.0075)), c.y.add(q.y.oneMinus().mul(.97).add(.015))).div(vec2(j.cols, j.rows))).rgb, poster = step(1.45, varying(positionGeometry, 'sq').y);
    // the lit panel above the sign: an invented poster, bands of colour that differ from stair to stair
    const h = k => fract(c.x.mul(.371).add(c.y.mul(.617)).add(k)), cy = q.y.add(q.x.mul(h(.13).sub(.5)).mul(.7)), A = mix(vec3(.75, .12, .08), vec3(.05, .25, .55), step(.5, h(.31))), B = mix(vec3(.88, .72, .30), vec3(.80, .86, .88), step(.5, h(.77))), ad = mix(mix(A, B, step(h(.55).mul(.4).add(.3), cy)), vec3(.9), step(q.y, .16)), rim = step(.03, q.x).mul(step(q.x, .97)).mul(step(.05, q.y)).mul(step(q.y, .95));
    const face2 = mix(map, ad.mul(rim).mul(.8), poster); sm.colorNode = face2; sm.roughness = .35; sm.emissiveNode = face2.mul(mix(float(.0), mix(float(.55), float(1.6), poster), U.night).add(poster.mul(.12))); sm.aoNode = skyVis(float(2), 0); this.sign = I(g, sm, 260, 'signs', false); return this;
  }
  matrix(s, k) { return new THREE.Matrix4().set(s.c, 0, -s.s * s.sx, s.x, k, 1, 0, s.y, s.s, 0, s.c * s.sx, s.z, 0, 0, 0, 1); }
  update(cam, force) {
    if (!this.sign) return; let sig = 0; for (const t of this.tiles.T.values()) if (t.dem) sig++; if (!force && sig === this.sig && this.at.distanceToSquared(cam) < 36) return; this.at.copy(cam); this.sig = sig; const L = []; for (const s of this.S) { const d = Math.hypot(s.x - cam.x, s.z - cam.z, (s.y - cam.y) * .8); if (d < 620 && this.tiles.known(s.x, s.z)) L.push([d, s]); } L.sort((a, b) => a[0] - b[0]);
    let n = 0, f = 0, w = 0, l = 0, g = 0; const O = this.tmp ||= new THREE.Matrix4(); this.live = L.map(v => v[1]);
    for (const [d, s] of L) { if (d < 75 && n < 40) this.near.setMatrixAt(n++, s.H); else if (f < 260) this.far.setMatrixAt(f++, s.H); if (d < 330 && w < 90) this.well.setMatrixAt(w++, s.M); if (g < 260) { this.sign.setMatrixAt(g, s.H); this.cell.setXY(g, s.k % 8, s.k >> 3); g++; } for (const x of [.02, LEN]) if (l < 600) { const z = s.side * (HW + RIM / 2); O.makeTranslation(x, 0, -z); O.premultiply(s.H); this.lamps.setMatrixAt(l++, O); } }
    this.near.count = n; this.far.count = f; this.well.count = w; this.lamps.count = l; this.sign.count = g; for (const m of [this.near, this.far, this.well, this.lamps, this.sign]) { m.instanceMatrix.needsUpdate = true; m.visible = m.count > 0; } this.cell.needsUpdate = true;
  }
  local(s, x, z) { const a = x - s.x, b = z - s.z; return [a * s.c + b * s.s, (b * s.c - a * s.s) / s.sx]; }
  // walking: height of the steps under a point, or null outside; y is the walker's foot
  floor(x, z, y) { for (const s of this.live || []) { if (Math.abs(x - s.x) > 13 || Math.abs(z - s.z) > 13) continue; const [u, v] = this.local(s, x, z); if (u < -.55 || u > END || Math.abs(v) > HW + (u < 0 ? RIM : 0)) continue; if (u < 0) return s.y + TOP + u * s.slope; if (u > LEN && y > s.y - 1.2) continue; return s.y + TOP - Math.min(DEEP, Math.max(0, u / RUN) * RISE); } return null; }
  // the kerb and railing hold from outside, the walls from inside; slides along them
  hold(p, m, foot) {
    for (const s of this.live || []) { if (Math.abs(p.x - s.x) > 14 || Math.abs(p.z - s.z) > 14) continue; const [u, v] = this.local(s, p.x, p.z), [U1, V1] = this.local(s, p.x + m.x, p.z + m.z), r = .28, deep = foot < s.y - 1.2, inside = Math.abs(v) < HW && u > -.05 && u < END && (u < LEN || deep); let a = U1, b = V1;
      if (inside) { b = clamp(b, -HW + r, HW - r); a = Math.min(a, deep ? END - .75 : LEN - .3 + (foot < s.y - .9 ? 9 : 0)); } else { if (deep || foot > s.y + 3.5) continue; const o = HW + RIM + r; if (a < -.12 - r || a > LEN + RIM + r || Math.abs(b) > o) continue; if (a < .05 && Math.abs(b) < HW - r * .6) continue; if (Math.abs(v) >= o - .02) b = Math.sign(v) * o; else if (u >= LEN + RIM + r - .02) a = LEN + RIM + r; else a = Math.min(u, -.12 - r); }
      if (a !== U1 || b !== V1) { const w = b * s.sx; m.x = s.x + a * s.c - w * s.s - p.x; m.z = s.z + a * s.s + w * s.c - p.z; } return inside; }
    return false;
  }
}
