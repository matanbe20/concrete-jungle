// Always-resident distance layer: far Manhattan, neighbouring boroughs, New Jersey and the regional ground map.
import { picture } from './picture.js'; import * as THREE from 'three/webgpu'; import { Fn, attribute, varying, vec2, vec3, float, mix, step, smoothstep, clamp, max, min, floor, fract, select, texture, positionWorld, normalGeometry, fwidth, hash, property, positionLocal, textureLoad, ivec2, int } from 'three/tsl'; import { U, BASE } from './env.js'; import { shownPosition } from './facade.js'; import { pulse, sparkle } from './pattern.js'; import { lampLight } from './sky_occ.js';
function massing() { // simple real-size blocks: floors and bays from true dimensions, no made-up shapes
  const m = new THREE.MeshStandardNodeMaterial(), s = varying(attribute('p4', 'vec4').w).setInterpolation('flat', 'either'), uv = attribute('fuv', 'vec4').mul(65535 / 64), u = varying(uv.x), W = varying(uv.y), top = varying(uv.z.sub(32)), g = varying(uv.w.sub(32)), up = varying(normalGeometry.y); const emi = property('vec3', 'cE'), ro = property('float', 'cR');
  m.colorNode = Fn(() => {
    const y = positionWorld.y.sub(g), H = top.sub(g), a = hash(s.mul(9173)), b = hash(s.mul(4111)), tall = smoothstep(38, 60, H), gl = tall.mul(step(.45, a)), wall = mix(mix(vec3(.30, .15, .10), vec3(.42, .33, .24), b), mix(vec3(.45, .42, .37), vec3(.24, .13, .09), step(.75, b)), step(.55, a)).mul(mix(.75, 1.1, b)).toVar(); wall.assign(mix(wall, mix(vec3(.15, .165, .175), vec3(.24, .25, .25), b), gl));
    const n = max(floor(W.div(mix(2.7, 1.7, gl)).add(.4)), 1), bx = u.div(max(W, .1).div(n)), fy = y.div(mix(3.2, 3.8, tall)), wx = clamp(fwidth(bx), 1e-4, 4), wy = clamp(fwidth(fy), 1e-4, 4), hw = mix(.24, .46, gl), cov = pulse(bx, float(.5).sub(hw), float(.5).add(hw), wx).mul(pulse(fy, mix(.26, .06, gl), mix(.8, .94, gl), wy)).mul(step(1.3, W)), lit = step(hash(floor(bx).add(floor(fy).mul(57)).add(s.mul(7919))), .36), near = smoothstep(1.2, .3, max(wx, wy));
    const roof = mix(vec3(.12, .115, .11), vec3(.42, .41, .40), step(.6, b)).mul(mix(.8, 1.1, a)), isR = step(.5, up); emi.assign(mix(vec3(1, .62, .32), vec3(.92, .94, 1), gl.mul(b)).mul(cov).mul(mix(sparkle(floor(bx), floor(fy), max(wx, wy), a).mul(.20), lit, near)).mul(U.night).mul(mix(.35, 1, a)).mul(1.05).mul(isR.oneMinus())); ro.assign(mix(mix(float(.9), float(.22), cov.mul(mix(.5, 1, gl))), .95, isR)); return mix(mix(wall, mix(vec3(.06, .065, .07), vec3(.13, .145, .155), gl), cov), roof, isR);
  })(); m.roughnessNode = ro; m.emissiveNode = emi; m.metalness = 0; return m;
}
export class Far {
  constructor(scene, tiles, facade) {
    // one texel per 512 m tile: 255 while the detailed tile is on screen, so shaders can hide the matching piece of the merged far meshes
    this.flag = new THREE.DataTexture(new Uint8Array(64 * 64), 64, 64, THREE.RedFormat); this.flag.minFilter = this.flag.magFilter = THREE.NearestFilter; this.flag.needsUpdate = true; this.flags = new Map();
    this.facade = facade; const id = attribute('tid', 'vec4').mul(255).round(); facade.positionNode = select(textureLoad(this.flag, ivec2(int(id.x), int(id.y))).r.greaterThan(.5), vec3(0), shownPosition());
    this.scene = scene; this.tiles = tiles; this.ctx = massing(); this.done = 0; this.total = 1; this.big = /[?&]far1\b/.test(location.search) ? 1 : 2; }
  async init() {
    const [j, hb, lb, far] = await Promise.all([fetch(BASE + 'tiles/ctx.json').then(r => r.json()), gun('tiles/ctx_h.bin'), gun('tiles/ctx_l.bin'), fetch(BASE + 'tiles/far.json').then(r => r.json())]); const t = await picture(BASE + 'tiles/ctx.webp'); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8;
    const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), c = texture(t, positionWorld.xz.sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h))); m.colorNode = c.rgb; m.maskNode = c.a.greaterThan(.5).and(textureLoad(this.flag, ivec2(int(floor(positionWorld.x.div(512)).add(32)), int(floor(positionWorld.z.negate().div(512)).add(32)))).r.lessThan(.5)); m.roughness = .95; m.emissiveNode = c.rgb.mul(vec3(1, .64, .36)).mul(lampLight(vec2(0)).mul(.9).add(.012)).mul(U.night); this.ground(j, new Int16Array(hb), new Uint8Array(lb), m); this.load(far.n);
  }
  ground(j, H, L, mat) {
    const S = j.step, K = 16, G = new Map(), at = (i, k) => H[Math.min(j.gh - 1, k) * j.gw + Math.min(j.gw - 1, i)] / 50 - .35; // 512 m pieces, drawn in 4 km blocks
    const ox = Math.floor(j.x0 / 512) * 512, oz = Math.floor(j.z0 / 512) * 512; for (let px = ox; px < j.x0 + j.w; px += 512) for (let pz = oz; pz < j.z0 + j.h; pz += 512) {
      let land = 0; const P = [], I = []; for (let k = 0; k <= K; k++) for (let i = 0; i <= K; i++) { const x = px + i * S, z = pz + k * S, u = Math.max(0, Math.min(j.gw - 1.001, (x - j.x0) / S)), v = Math.max(0, Math.min(j.gh - 1.001, (z - j.z0) / S)), a = u | 0, b = v | 0, f = u - a, g = v - b; land |= L[b * j.gw + a]; P.push(x, (at(a, b) * (1 - f) + at(a + 1, b) * f) * (1 - g) + (at(a, b + 1) * (1 - f) + at(a + 1, b + 1) * f) * g, z); if (i < K && k < K && x >= j.x0 - 1 && z >= j.z0 - 1 && x + S <= j.x0 + j.w && z + S <= j.z0 + j.h) { const q = k * (K + 1) + i; I.push(q, q + K + 1, q + 1, q + 1, q + K + 1, q + K + 2); } }
      if (!land || !I.length) continue; const id = 'b' + Math.floor(px / 2048 / this.big) + '_' + Math.floor(pz / 2048 / this.big); if (!G.has(id)) G.set(id, { P: [], I: [] }); const q = G.get(id), n = q.P.length / 3; for (const v of P) q.P.push(v); for (const v of I) q.I.push(v + n); }
    for (const [id, q] of G) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(q.P, 3)); g.setIndex(q.I); g.computeVertexNormals(); g.computeBoundingSphere(); const x = new THREE.Mesh(g, mat); x.receiveShadow = true; x.name = 'fg'; x.matrixAutoUpdate = false; this.scene.add(x); }
  }
  load(n) { this.total = n; let next = 0; const W = Array.from({ length: 3 }, () => { const w = new Worker(new URL('./worker.js', import.meta.url), { type: 'module' }), go = () => next < n ? w.postMessage({ id: next, url: BASE + 'tiles/far/' + next++ + '.bin', bundle: 1 }) : w.terminate(); w.onmessage = ({ data }) => { if (data.err) console.error(data.err); else for (const { h, out } of data.list) this.build(h, out); this.done++; if (this.done === n) this.merge(); go(); }; go(); return w; }); }
  build(h, o) { (this.cells ||= []).push({ h, o }); }
  // cells share meshes (boroughs 4 km, Manhattan 2 km): the cost of a frame is mostly the number of objects, not their triangles
  merge() { const own = this.cells.filter(c => c.h.far === 'm'), rest = this.cells.filter(c => c.h.far !== 'm'); this.cells = null; const B = this.big; this.join(rest, 2048 * B, 32, 16 / B, this.ctx, 'fc'); this.join(own, 1024 * B, 64, 32 / B, this.facade, 'fm'); }
  join(cells, S, from, to, mat, name) { // from/to: position steps per metre before and after
    const G = new Map(), K = 32767 / to, f = to / from; for (const c of cells) { const k = Math.floor(c.h.c[0] / S) + '_' + Math.floor(c.h.c[1] / S); (G.get(k) || G.set(k, []).get(k)).push(c); }
    for (const [k, L] of G) {
      const [i, j] = k.split('_').map(Number), cx = (i + .5) * S, cz = (j + .5) * S; let nv = 0, ni = 0; for (const { o } of L) { nv += o.bpos.byteLength / 8; ni += o.bi0.byteLength / 4; }
      const own = name === 'fm', P = new Int16Array(nv * 4), N = new Int8Array(nv * 4), T = new Uint16Array(nv * 4), I = new Uint32Array(ni), D = own && new Uint8Array(nv * 4), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; let a = 0, b = 0;
      for (const { h, o } of L) {
        const p = new Int16Array(o.bpos), q = new Uint32Array(o.bi0), d = [(h.c[0] - cx) * to, 0, (h.c[1] - cz) * to], n = p.length / 4;
        for (let s = 0; s < p.length; s += 4) { const e = a * 4 + s; for (let c = 0; c < 3; c++) { const v = Math.round(p[s + c] * f + d[c]); if (v > 32767 || v < -32767) throw new Error('far merge out of range'); P[e + c] = v; if (v < lo[c]) lo[c] = v; if (v > hi[c]) hi[c] = v; } P[e + 3] = p[s + 3]; if (own) { D[e] = h.i + 32; D[e + 1] = h.j + 32; } }
        N.set(new Int8Array(o.bnor), a * 4); T.set(new Uint16Array(o.buv), a * 4); for (let s = 0; s < q.length; s++) I[b + s] = q[s] + a; a += n; b += q.length;
      }
      const g = new THREE.BufferGeometry(), p = new THREE.BufferAttribute(P, 4, true); g.setAttribute('position', p); g.setAttribute('p4', p); g.setAttribute('normal', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('fuv', new THREE.BufferAttribute(T, 4, true)); if (own) g.setAttribute('tid', new THREE.BufferAttribute(D, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1));
      g.boundingBox = new THREE.Box3(new THREE.Vector3(...lo).divideScalar(32767), new THREE.Vector3(...hi).divideScalar(32767)); g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
      const m = new THREE.Mesh(g, mat); m.scale.setScalar(K); m.position.set(cx, 256, cz); m.updateMatrix(); m.updateMatrixWorld(true); m.matrixAutoUpdate = false; m.castShadow = own; m.receiveShadow = true; m.name = name; this.scene.add(m);
    }
  }
  update() { const d = this.flag.image.data; let ch = false; for (const t of this.tiles.T.values()) { const v = t.st === 2 ? 255 : 0, i = this.flags.get(t.key) ?? this.slot(t.key); if (d[i] !== v) { d[i] = v; ch = true; } } if (ch) this.flag.needsUpdate = true; }
  slot(key) { const [i, j] = key.split('_').map(Number), s = (j + 32) * 64 + i + 32; if (i < -32 || i > 31 || j < -32 || j > 31) throw new Error('tile outside flag map ' + key); this.flags.set(key, s); return s; }
}
const gun = async u => { const ab = await fetch(BASE + u).then(r => r.arrayBuffer()), m = new Uint8Array(ab, 0, 2); return m[0] === 0x1f && m[1] === 0x8b ? new Response(new Blob([ab]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : ab; };
