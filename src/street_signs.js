// Street-name signs with the real names from the city's centerline file (positions: pipeline/build_signs.py).
import * as THREE from 'three/webgpu'; import { attribute, varying, vec2, vec3, float, mix, texture, select, min, smoothstep, normalGeometry, positionGeometry, abs } from 'three/tsl'; import { U, BASE } from './env.js'; import { skyVis } from './sky_occ.js';
const ROW = 56, WIDE = 4096, H = .26, PAD = 22; // pixels per name row; blade height in metres
function atlas(names) { // every name once, packed in rows; one 8-bit channel
  const c = document.createElement('canvas'), x = c.getContext('2d', { willReadFrequently: true }), font = '600 43px "Arial Narrow", "Liberation Sans Narrow", Arial, sans-serif'; x.font = font; const R = []; let px = 0, row = 0;
  for (const n of names) { const w = Math.ceil(x.measureText(n).width) + PAD * 2; if (px + w > WIDE) { px = 0; row++; } R.push([px, row, w]); px += w; }
  c.width = WIDE; c.height = (row + 1) * ROW; x.fillStyle = '#000'; x.fillRect(0, 0, c.width, c.height); x.font = font; x.fillStyle = '#fff'; x.textBaseline = 'middle'; names.forEach((n, i) => x.fillText(n, R[i][0] + PAD, (R[i][1] + .53) * ROW));
  const s = x.getImageData(0, 0, c.width, c.height).data, d = new Uint8Array(c.width * c.height); for (let i = 0; i < d.length; i++) d[i] = s[i * 4];
  const t = new THREE.DataTexture(d, c.width, c.height, THREE.RedFormat); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return { t, R, h: c.height };
}
export async function streetSigns(tiles, pools) {
  const D = await fetch(BASE + 'tiles/signs.json').then(r => r.json()), { t, R, h } = atlas(D.names), blade = new THREE.BoxGeometry(1, 1, 1).translate(.5, 0, 0), pole = new THREE.CylinderGeometry(.035, .035, 1, 7).translate(0, .5, 0);
  const m = new THREE.MeshStandardNodeMaterial(), q = attribute('idat', 'vec4'), face = varying(abs(normalGeometry.z), 'sF'), u = varying(select(normalGeometry.z.greaterThan(0), positionGeometry.x, positionGeometry.x.oneMinus()), 'sU'), v = varying(float(.5).sub(positionGeometry.y), 'sV'), r = varying(q, 'sR');
  const ink = texture(t, vec2(r.x.add(u.mul(r.z)), r.y.add(v.mul(ROW / h)))).r, d = min(min(u, u.oneMinus()).mul(abs(r.w)), min(v, v.oneMinus()).mul(H)), rim = smoothstep(.010, .014, d).mul(smoothstep(.024, .020, d)); // thin white border just inside the edge
  const c = mix(select(r.w.lessThan(0), vec3(.012, .035, .20), vec3(.006, .115, .055)), vec3(.80, .82, .80), ink.max(rim).mul(select(face.greaterThan(.5), 1, 0))); m.colorNode = c; m.roughness = .5; m.aoNode = skyVis(float(3), 0); m.emissiveNode = c.mul(U.night).mul(.35); // reflective sheeting stays legible at night
  const steel = new THREE.MeshStandardNodeMaterial({ color: 0x5c6062, roughness: .55, metalness: .4 }); steel.aoNode = skyVis(float(2), 0);
  pools.def('blade', [{ name: 'blade', geo: blade, mat: m, far: 320, shadow: 0, cap: 1500 }]); pools.def('spole', [{ name: 'spole', geo: pole, mat: steel, far: 260, shadow: 1, cap: 600 }]);
  tiles.hooks.push((T, hd, o) => {
    const S = D.tiles[T.key]; if (!S) return; const [cx, cz] = hd.c, P = [], B = [], sig = o.sig ? new Float32Array(o.sig) : [], n = hd.b.sig?.c || 5;
    for (const [e, no, au, av, ai, bu, bv, bi, xi] of S) {
      let x = e, z = -no, best = 49, r0 = .05; for (let i = 0; i < sig.length; i += n) { const sx = sig[i] + cx, sz = sig[i + 2] + cz, k = (sx - e) ** 2 + (sz + no) ** 2; if (k < best) { best = k; x = sx; z = sz; r0 = .12; } } // share the traffic-signal pole when one stands at this corner
      const y = tiles.height(x, z) + .1, top = r0 < .1 ? 3.76 : 4.35; if (r0 < .1) P.push([x, y, z, 0, 1, 3.95, 1]);
      for (const [du, dv, i, up, blue] of [[au, av, ai, 0], [bu, bv, bi, -.31], ...(xi == null ? [] : [xi[0] ? [bu, bv, xi[1], -.62, 1] : [au, av, xi[1], -.62, 1]])]) { const [px, row, w] = R[i], L = w / ROW * H; B.push([x + du * r0, y + top + up, z - dv * r0, Math.atan2(dv, du), L, H, .025, px / WIDE, row * ROW / h, w / WIDE, blue ? -L : L]); }
    }
    pools.add(T.key, 'spole', P); pools.add(T.key, 'blade', B);
  });
}
