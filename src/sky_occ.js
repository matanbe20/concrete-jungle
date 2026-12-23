import { BASE } from './env.js'; import * as THREE from 'three/webgpu'; import { texture, vec2, positionWorld, float, uniform, max, Fn, exp, clamp, smoothstep } from 'three/tsl'; import { U } from './env.js';
let node, lamp; export async function loadSVF() { const j = await (await fetch(BASE + 'tiles/svf.json')).json(), t = await new THREE.TextureLoader().loadAsync(BASE + 'tiles/svf.png'); t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  const l = await new THREE.TextureLoader().loadAsync(BASE + 'tiles/lamp.png'); l.colorSpace = THREE.NoColorSpace; l.flipY = false; l.generateMipmaps = false; l.minFilter = THREE.LinearFilter; l.needsUpdate = true;
  lamp = off => { const uv = positionWorld.xz.add(off).sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h)), v = texture(l, uv).r; return v.mul(v).mul(2); };
  node = (y, up) => { const uv = positionWorld.xz.sub(vec2(j.x0, j.z0)).div(vec2(j.w, j.h)), h = texture(t, uv).r.mul(127.5), a = max(h.sub(y), 0).div(17); return float(1).div(a.mul(up ? .85 : 1.15).add(1)); }; }
// inside Times Square (between 42nd and 48th Street) the lamps are few and dimmed: there the screens light the street
const square = Fn(() => { const p = positionWorld.xz.sub(vec2(-60, -850)), a = vec2(.29, -.957), l = clamp(p.dot(a), 0, 520); return smoothstep(130, 60, p.sub(a.mul(l)).length()); });
export const lampLight = off => lamp(off).mul(square().mul(-.7).add(1));
export const skyVis = (y, up) => node(y, up);
