// Cinematic tour: ten slow camera moves over real places, morning to night. A dip to black hides each jump until the city there has loaded.
import * as THREE from 'three/webgpu'; import { LIBERTY_AT } from './liberty.js';
const V = (x, y, z) => new THREE.Vector3(x, y, z), ease = t => t * t * (3 - 2 * t), rad = d => d * Math.PI / 180;
export function shots(ll) {
  const at = (lat, lon, y) => { const [x, z] = ll(lat, lon); return V(x, y, z); }, path = (P, L) => { const c = P.length > 2 && new THREE.CatmullRomCurve3(P, false, 'centripetal'); return t => [c ? c.getPoint(t) : P[0].clone().lerp(P[1], t), L.length > 1 ? L[0].clone().lerp(L[1], t) : L[0]]; };
  const orbit = (c, r0, r1, a0, a1, y0, y1, ly0, ly1 = ly0) => t => { const a = rad(a0 + (a1 - a0) * t), r = r0 + (r1 - r0) * t; return [V(c.x + Math.sin(a) * r, y0 + (y1 - y0) * t, c.z - Math.cos(a) * r), V(c.x, ly0 + (ly1 - ly0) * t, c.z)]; }; // angles are compass bearings from the subject
  const lady = V(LIBERTY_AT[0], 0, -LIBERTY_AT[1]);
  return [
    { name: 'Statue of Liberty', sub: 'Liberty Island, 1886', h: 8.4, s: 13, f: orbit(lady, 210, 120, 195, 128, 34, 82, 58, 74) },
    { name: 'Lower Manhattan', sub: 'From the Upper Bay', h: 9.4, s: 13, f: path([V(-1500, 60, 6500), V(-1750, 130, 5950), V(-2150, 230, 5450)], [V(-2150, 150, 4100), V(-2250, 210, 4000)]) },
    { name: 'Brooklyn Bridge', sub: 'East River, 1883', h: 10.2, s: 13, f: path([at(40.7044, -73.9920, 14), at(40.7032, -73.9945, 34), at(40.7022, -73.9975, 62)], [at(40.7061, -73.9969, 48), at(40.7078, -73.9990, 60)]) },
    { name: 'Flatiron Building', sub: 'Fifth Avenue and Broadway, 1902', h: 11.2, s: 12, f: path([at(40.7434, -73.9874, 66), at(40.7423, -73.9885, 34)], [at(40.7411, -73.9897, 52), at(40.7411, -73.9897, 44)]) },
    { name: 'Central Park', sub: 'The Lake and Midtown', h: 15.6, s: 14, f: path([at(40.7812, -73.9672, 190), at(40.7775, -73.9700, 135), at(40.7735, -73.9722, 105)], [at(40.7660, -73.9785, 130), at(40.7655, -73.9790, 170)]) },
    { name: 'Empire State Building', sub: 'Fifth Avenue and 34th Street, 1931', h: 18.2, s: 14, f: orbit(V(0, 0, 0), 520, 430, 195, 262, 285, 350, 260, 290) },
    { name: 'George Washington Bridge', sub: 'Hudson River, 1931', h: 19.5, s: 13, f: path([at(40.8405, -73.9555, 24), at(40.8425, -73.9550, 55), at(40.8445, -73.9548, 95)], [at(40.8522, -73.9510, 88), at(40.8524, -73.9525, 92)]) },
    { name: 'Chrysler Building', sub: 'Lexington Avenue and 42nd Street, 1930', h: 20.35, s: 14, f: orbit(at(40.7516, -73.9755, 0), 430, 330, 85, 150, 215, 300, 220, 250) },
    { name: 'Times Square', sub: 'Broadway and Seventh Avenue, in the rain', h: 21.6, weather: 'rain', s: 13, fov: 62, f: path([at(40.75895, -73.98490, 18.5), at(40.7584, -73.98518, 20)], [at(40.7566, -73.9863, 42), at(40.7560, -73.9866, 46)]) },
    { name: 'Midtown at night', sub: 'From above Rockefeller Center', h: 21.9, s: 15, f: path([at(40.7593, -73.9791, 285), at(40.7580, -73.9799, 330)], [at(40.7484, -73.9857, 190), at(40.7300, -73.9930, 150)]) },
  ];
}
export class Tour {
  constructor(app, el) {
    Object.assign(this, { app, el, on: false, L: shots(app.ll) }); el.innerHTML = '<div id="fade"></div><div id="cap" aria-live="polite"><h2></h2><p></p></div><div id="tctl"><button data-t="-1" aria-label="Previous place">Back</button><button data-t="1" aria-label="Next place">Next</button><button data-t="0">End tour</button></div>';
    const $ = s => el.querySelector(s); this.fade = $('#fade'); this.cap = $('#cap'); el.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; b.blur(); +b.dataset.t ? this.go(this.i + +b.dataset.t) : this.end(); });
    addEventListener('keydown', e => { if (!this.on || e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; if (e.code === 'ArrowRight') this.go(this.i + 1); else if (e.code === 'ArrowLeft') this.go(this.i - 1); else if (e.code === 'Escape' || /^(Key[WASDEQF]|Digit[1-5])$/.test(e.code)) this.end(); });
  }
  start() { if (this.on) return; const { app } = this, c = app.cam, s = app.state; app.find.clear(); document.exitPointerLock?.(); app.panel.toggle(false); this.back = { p: c.position.clone(), r: [c.rotation.x, c.rotation.y], fov: c.fov, h: s.h, weather: s.weather, play: s.play }; app.ctl.k.clear(); app.ctl.vel.set(0, 0, 0); this.on = true; document.body.classList.add('tour'); this.i = 0; this.shown = null; this.go(0); }
  go(i) { if (i < 0) i = 0; if (i >= this.L.length) return this.end(); this.i = i; this.st = 'out'; this.t = 0; this.fade.classList.add('on'); this.cap.classList.remove('on'); }
  end() { if (!this.on || this.st === 'end') return; this.st = 'end'; this.t = 0; this.fade.classList.add('on'); this.cap.classList.remove('on'); }
  pose(q, t) { const [p, l] = q.f(t), c = this.app.cam; c.position.copy(p); const v = l.clone().sub(p).normalize(); c.rotation.set(Math.asin(v.y), Math.atan2(-v.x, -v.z), 0); const f = q.fov || 50; if (c.fov !== f) { c.fov = f; c.updateProjectionMatrix(); } }
  loaded() { const T = this.app.tiles; if (T.pending) return false; for (const t of T.T.values()) if (t.d < T.opt.radius * .9 && t.st !== 2) return false; return true; }
  update(dt) {
    if (!this.on) return; const { app } = this, q = this.L[this.i]; this.t += dt;
    if (this.st === 'out' || this.st === 'end') { if (this.shown) this.pose(this.shown, Math.min(1, ease(Math.min(1, this.u))));
      if (this.t < .65) return; if (this.st === 'end') { const b = this.back, c = app.cam; c.position.copy(b.p); c.rotation.set(b.r[0], b.r[1], 0); c.fov = b.fov; c.updateProjectionMatrix(); app.set({ h: b.h, weather: b.weather, play: b.play, instant: true }); this.on = false; document.body.classList.remove('tour'); this.fade.classList.remove('on'); return; }
      app.set({ h: q.h, weather: q.weather || 'clear', play: false, instant: true }); this.pose(q, 0); this.st = 'load'; this.t = 0; this.u = 0; return; }
    if (this.st === 'load') { this.pose(q, 0); if (this.t < .5 || (!this.loaded() && this.t < 12)) return; this.cap.querySelector('h2').textContent = q.name; this.cap.querySelector('p').textContent = q.sub; this.cap.classList.add('on'); this.fade.classList.remove('on'); this.st = 'play'; this.t = 0; this.shown = q; }
    if (this.st === 'play') { this.u = Math.min(1, this.t / q.s); this.pose(q, ease(this.u)); if (this.t > q.s - .6) this.go(this.i + 1); }
  }
}
