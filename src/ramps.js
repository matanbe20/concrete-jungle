// Pieces of roadway between the end of a bridge deck and the street, where the two surveys do not meet (tools/ramps.mjs measures them).
import * as THREE from 'three/webgpu'; import D from './ramps.json';
export class Ramps {
  constructor(scene, B, ground) {
    this.L = D.map(r => { const b = B[r.b]; return { ...r, B: b, E: r.e ? b.s1 : b.s0, k: r.e ? 1 : -1 }; }); // drawn with the material of the streets, whose colours follow the place in the world
    for (const r of this.L) { const c = r.B.at(r.E, 0, (r.o0 + r.o1) / 2), K = 64, Y = 128, P = [], I = [], cols = r.y[0].length, put = (d, o, y, cls) => { const [x, , z] = r.B.at(r.E + r.k * d, 0, o); P.push(Math.round((x - c[0]) / K * 32767), Math.round(y / Y * 32767), Math.round((z - c[2]) / K * 32767), cls); return P.length / 4 - 1; }, O = (i, j) => { const [a, b] = this.edges(r, j * 2); return a + (b - a) * i / (cols - 1); }, quad = (a, b, c, d) => I.push(a, b, c, c, b, d);
      const top = r.y.map((q, j) => q.map((y, i) => put(j * 2, O(i, j), y, 0))); for (let j = 1; j < top.length; j++) for (let i = 1; i < cols; i++) quad(top[j - 1][i - 1], top[j][i - 1], top[j - 1][i], top[j][i]); for (const i of [0, cols - 1]) for (let j = 1; j < r.y.length; j++) quad(put(j * 2 - 2, O(i, j - 1), r.y[j - 1][i], 8), put(j * 2, O(i, j), r.y[j][i], 8), put(j * 2 - 2, O(i, j - 1), r.y[j - 1][i] - 4, 8), put(j * 2, O(i, j), r.y[j][i] - 4, 8));
      const g = new THREE.BufferGeometry(), a = new THREE.BufferAttribute(new Int16Array(P), 4, true); g.setAttribute('position', a); g.setAttribute('p4', a); g.setIndex(I); const m = new THREE.Mesh(g, ground); m.scale.set(K, Y, K); m.position.set(c[0], 0, c[2]); m.name = 'g'; m.receiveShadow = true; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 15 / Y, 0), 1.2); m.updateMatrixWorld(true); m.matrixAutoUpdate = false; scene.add(m); }
  }
  /** its two edges, d metres from the deck */
  edges(r, d) { const f = d / r.len; return [r.o0 + (r.w0 - r.o0) * f, r.o1 + (r.w1 - r.o1) * f]; }
  /** height of the ramp at x, z, or null */
  at(x, z) { for (const r of this.L) { const [s, o] = r.B.so(x, z), d = (s - r.E) * r.k; if (d < 0 || d > r.len) continue; const [a0, a1] = this.edges(r, d); if (o < a0 || o > a1) continue; const v = Math.min(r.y.length - 1.0001, d / 2), u = Math.min(r.y[0].length - 1.0001, (o - a0) / (a1 - a0) * (r.y[0].length - 1)), j = v | 0, i = u | 0, a = r.y[j], b = r.y[j + 1], f = v - j, g = u - i; return (a[i] * (1 - g) + a[i + 1] * g) * (1 - f) + (b[i] * (1 - g) + b[i + 1] * g) * f; } return null; }
}
