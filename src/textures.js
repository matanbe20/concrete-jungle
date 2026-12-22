import { BASE } from './env.js'; import * as THREE from 'three/webgpu'; import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
// Individual KTX2 layers -> one GPU-compressed texture array per map
export async function loadArrays(renderer, tick) {
  const l = new KTX2Loader().setTranscoderPath(BASE + 'basis/').detectSupport(renderer), idx = await (await fetch(BASE + 'tex/index.json')).json(), out = {};
  for (const set of ['facade', 'ground']) for (const kind of ['diff', 'arm', 'nor']) {
    const T = await Promise.all(idx[set].map(n => l.loadAsync(`${BASE}tex/${n}_${kind}.ktx2`).then(t => (tick?.(), t)))); const t0 = T[0];
    const mip = t0.mipmaps.map((m, i) => { const s = m.data.byteLength, d = new Uint8Array(s * T.length); T.forEach((t, k) => d.set(new Uint8Array(t.mipmaps[i].data.buffer, t.mipmaps[i].data.byteOffset, s), k * s)); return { data: d, width: m.width, height: m.height }; });
    const a = new THREE.CompressedArrayTexture(mip, t0.image.width, t0.image.height, T.length, t0.format, t0.type); a.wrapS = a.wrapT = THREE.RepeatWrapping; a.minFilter = THREE.LinearMipmapLinearFilter; a.magFilter = THREE.LinearFilter; a.anisotropy = 8; a.colorSpace = THREE.NoColorSpace; a.needsUpdate = true; out[set + kind] = a; T.forEach(t => t.dispose());
  }
  l.dispose(); return out;
}
