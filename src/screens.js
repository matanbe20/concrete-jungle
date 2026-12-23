// Times Square displays: framed boxes on the real walls (pipeline/build_screens.py) showing adverts for invented brands (pipeline/build_ads.py).
import { picture as load } from './picture.js'; import * as THREE from 'three/webgpu'; import { Fn, attribute, varying, vec2, vec3, float, mix, texture, select, min, max, floor, fract, hash, smoothstep, clamp, fwidth, dFdx, dFdy, frontFacing } from 'three/tsl'; import { U, BASE } from './env.js'; import { ScreenLight } from './screenlight.js';
const NEWS = 'TIMES SQUARE   •   CURTAIN UP AT 8:00 TONIGHT   •   SUBWAY: N Q R W S 1 2 3 7   •   CLEAR SKIES OVER THE HARBOR   •   MIDNIGHT ON MERCER ADDS SUNDAY MATINEE   •   FERRIES RUNNING ON SCHEDULE   •   ';
function ribbon() { const c = document.createElement('canvas'); c.width = 4096; c.height = 64; const x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, 4096, 64); x.fillStyle = '#fff'; x.font = '700 44px "Arial Narrow", Arial'; x.textBaseline = 'middle'; x.scale(4096 / x.measureText(NEWS).width, 1); x.fillText(NEWS, 0, 34); const t = new THREE.CanvasTexture(c); t.flipY = false; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 8; return t; }
export async function screens(scene, marquees, extra = []) {
  const [L, ads] = await Promise.all([fetch(BASE + 'tiles/screens.json').then(r => r.json()), load(BASE + 'tiles/ads.webp')]); ads.colorSpace = THREE.SRGBColorSpace; ads.flipY = false; ads.anisotropy = 8;
  const P = [], N = [], Q = [], S = [], I = []; L.forEach(([e, n, y, az, w, h, d, k, ad, u0, u1, W, g], i) => { // u0..u1: this face's part of a display that runs round corners, W: its whole length, g: first face
   
    const a = az * Math.PI / 180, m = [Math.cos(a), 0, -Math.sin(a)], t = [-Math.sin(a), 0, -Math.cos(a)], c = [e, y, -n], at = (u, v, o) => [0, 1, 2].map(j => c[j] + t[j] * u * w / 2 + (j === 1 ? v * h / 2 : 0) + m[j] * o);
    const face = (p, nn, front) => { const b = P.length / 3; p.forEach((q, j) => { P.push(...q); N.push(...nn); Q.push([u0, u1, u1, u0][j], [1, 1, 0, 0][j]); S.push(W, h, front ? k : 9, g + ad / 32); }); I.push(b, b + 1, b + 2, b, b + 2, b + 3); };
    face([at(-1, -1, d), at(1, -1, d), at(1, 1, d), at(-1, 1, d)], m, 1); if (u1 > .999) face([at(1, -1, d), at(1, -1, 0), at(1, 1, 0), at(1, 1, d)], t); if (u0 < .001) face([at(-1, -1, 0), at(-1, -1, d), at(-1, 1, d), at(-1, 1, 0)], t.map(v => -v)); face([at(-1, 1, d), at(1, 1, d), at(1, 1, 0), at(-1, 1, 0)], [0, 1, 0]); face([at(-1, -1, 0), at(1, -1, 0), at(1, -1, d), at(-1, -1, d)], [0, -1, 0]);
  });
  const g = new THREE.BufferGeometry(); for (const [k, a, n] of [['position', P, 3], ['normal', N, 3], ['uv', Q, 2], ['scr', S, 4]]) g.setAttribute(k, new THREE.Float32BufferAttribute(a, n)); g.setIndex(I); g.computeBoundingSphere();
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide }), s = varying(attribute('scr', 'vec4')).setInterpolation('flat', 'either'), q = varying(attribute('uv', 'vec2')), w = s.x, h = s.y, k = s.z, id = floor(s.w), first = fract(s.w).mul(32).add(.5).floor(), news = ribbon();
  const picture = Fn(() => {
    const r1 = hash(id.add(3)), T = U.time.div(12).add(r1.mul(.25)), turn = floor(T), fade = smoothstep(0, .06, fract(T)), wide = k.lessThan(.5), tall = k.greaterThan(.5).and(k.lessThan(1.5)), band = k.greaterThan(3.5), n = select(band, 2, select(wide, 12, select(tall, 8, 16))), asp = select(band, 4, select(wide, 2, select(tall, .5, 1))), size = select(band, vec2(1 / 2, 1 / 8), select(wide, vec2(1 / 4, 1 / 8), select(tall, vec2(1 / 8, 2 / 8), vec2(1 / 8, 1 / 8))));
    const a = w.div(h), fit = vec2(min(a.div(asp), 1), min(asp.div(a), 1)), p = q.sub(.5).mul(fit), dx = dFdx(q).mul(fit).mul(size), dy = dFdy(q).mul(fit).mul(size);
    const ad = j => { const c = first.add(j.mul(5)).mod(n), col = select(wide, c.mod(4), c.mod(8)), row = select(band, 7 / 8, select(wide, floor(c.div(4)).div(8), select(tall, 3 / 8, floor(c.div(8)).add(5).div(8)))), z = mix(.97, .90, clamp(T.sub(j), 0, 1.06)); return texture(ads, vec2(col.mul(size.x), row).add(clamp(p.mul(z).add(.5), .004, .996).mul(size))).grad(dx, dy).rgb; };
    const img = mix(ad(turn.sub(1)), ad(turn), fade), strip = vec2(q.x.mul(w).div(h.mul(.9)).mul(64 / 4096).add(U.time.mul(.022)).add(r1), q.y), txt = texture(news, strip).r, rib = mix(vec3(.004, .004, .006), mix(vec3(1, .62, .16), vec3(.95, .97, 1), hash(id.add(5)).step(.5)), txt);
    return select(k.greaterThan(2.5).and(k.lessThan(3.5)), rib, img);
  });
  const edge = min(min(q.x, q.x.oneMinus()).mul(w), min(q.y, q.y.oneMinus()).mul(h)), aa = max(fwidth(edge), .004), on = smoothstep(float(.16).sub(aa), float(.16).add(aa), edge).mul(select(k.lessThan(8.5).and(frontFacing), 1, 0)); // backs stay dark
  const px = q.mul(vec2(w, h)).mul(28), fw = max(fwidth(px.x), fwidth(px.y)), dots = smoothstep(.62, .30, fract(px).sub(.5).length()), led = mix(1, dots.mul(1.7), smoothstep(.45, .15, fw)); // separate diodes when you stand close
  m.colorNode = mix(vec3(.035, .036, .04), vec3(.010), on); m.roughnessNode = mix(.6, .38, on); m.metalness = 0; m.emissiveNode = picture().mul(led).mul(mix(1.25, 2.1, U.night)).mul(on); // daylight displays are about as bright as sunlit white paper
  const own = import.meta.env.DEV && await personal(L); if (own) scene.add(own);
  const x = new THREE.Mesh(g, m); x.name = 'screens'; x.castShadow = x.receiveShadow = true; x.matrixAutoUpdate = false; scene.add(x); x.light = new ScreenLight(L.concat(extra), ads.image, marquees); return x;
}
// Only on the developer's own computer: public/private/screen.jpg (never committed or published) hangs on the tall display of One Times Square, as it is, only scaled. Second panel from the street.
async function personal(L) {
  const r = await fetch(BASE + 'private/screen.jpg'); if (!r.ok || !/^image/.test(r.headers.get('content-type') || '')) return null;
  const t = await new THREE.TextureLoader().loadAsync(BASE + 'private/screen.jpg'); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; const q = L.filter(s => Math.hypot(s[0] + 72, s[1] - 887) < 9 && Math.abs(s[4] - 10) < .1).sort((a, b) => a[2] - b[2])[1]; if (!q) return null;
  const [e, n, y, az, w, h, d] = q, a = az * Math.PI / 180, k = Math.min((w - .3) / t.image.width, (h - .3) / t.image.height), m = new THREE.MeshStandardNodeMaterial({ color: 0, roughness: .4 }); m.emissiveNode = texture(t).rgb.mul(mix(1.25, 2.1, U.night));
  const x = new THREE.Mesh(new THREE.PlaneGeometry(t.image.width * k, t.image.height * k), m); x.name = 'personal'; x.position.set(e + Math.cos(a) * (d + .06), y, -n - Math.sin(a) * (d + .06)); x.rotation.y = a + Math.PI / 2; return x;
}
