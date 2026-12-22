// Address search and building information. Data: pipeline/build_find.py (city address points and place names) and the building table.
import { LIBERTY, LIBERTY_AT } from './liberty.js'; import * as THREE from 'three/webgpu'; import { U, BASE } from './env.js'; import { gunzip } from './textures.js';
const WORDS = { street: 'st', str: 'st', saint: 'st', avenue: 'ave', av: 'ave', west: 'w', east: 'e', north: 'n', south: 's', boulevard: 'blvd', place: 'pl', drive: 'dr', road: 'rd', square: 'sq', plaza: 'plz', terrace: 'ter', lane: 'ln', alley: 'aly', parkway: 'pkwy', circle: 'cir', court: 'ct', fort: 'ft', center: 'centre', first: '1', second: '2', third: '3', fourth: '4', fifth: '5', sixth: '6', seventh: '7', eighth: '8', ninth: '9', tenth: '10', eleventh: '11', twelfth: '12', building: 'bldg' };
export const words = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f'’.]/g, '').replace(/\b(mac|mc) /g, '$1').replace(/,.*\b(ny|new york|manhattan)\b.*$/, '').replace(/[^a-z0-9/]+/g, ' ').trim().split(' ').filter(Boolean).map(w => WORDS[w] || w.replace(/^(\d+)(st|nd|rd|th)$/, '$1'));
const ALIAS = { 'Avenue of the Americas': '6th avenue', 'Lenox Avenue': 'malcolm x boulevard', 'Malcolm X Boulevard': 'lenox avenue', 'Adam Clayton Powell Jr Boulevard': '7th avenue', 'Frederick Douglass Boulevard': '8th avenue', 'Cathedral Parkway': 'west 110th street', 'Central Park South': 'west 59th street', 'Central Park West': '8th avenue', 'Dr M L King Jr Boulevard': 'west 125th street' };
const USE = { A: 'House', B: 'Two-family house', C: 'Walk-up apartments', D: 'Elevator apartments', E: 'Warehouse', F: 'Factory', G: 'Garage', H: 'Hotel', I: 'Hospital or health', J: 'Theatre', K: 'Shops', L: 'Loft building', M: 'Place of worship', N: 'Residential care', O: 'Offices', P: 'Culture or assembly', Q: 'Recreation', R: 'Condominium', S: 'Homes over shops', T: 'Transport', U: 'Utility', W: 'School or college', Y: 'Government' };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]), wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), V = (x, y, z) => new THREE.Vector3(x, y, z);
export class Find {
  constructor(app, el) {
    Object.assign(this, { app, el, sel: 0, L: [] }); el.innerHTML = '<input type="text" role="combobox" aria-expanded="false" aria-controls="hits" aria-label="Find an address or place" placeholder="Find an address or place" autocomplete="off" spellcheck="false"><ul id="hits" role="listbox" aria-label="Results"></ul><section id="card" aria-live="polite" hidden></section>';
    this.input = el.querySelector('input'); this.hits = el.querySelector('#hits'); this.card = el.querySelector('#card'); const i = this.input;
    i.addEventListener('input', () => this.show(this.search(i.value))); i.addEventListener('focus', () => { document.exitPointerLock?.(); i.select(); if (i.value) this.show(this.search(i.value)); }); i.addEventListener('blur', () => setTimeout(() => this.show([]), 150));
    i.addEventListener('keydown', e => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); if (this.L.length) { this.sel = (this.sel + (e.key === 'ArrowDown' ? 1 : this.L.length - 1)) % this.L.length; this.mark(); } } else if (e.key === 'Enter') { if (this.L[this.sel]) this.go(this.L[this.sel]); } else if (e.key === 'Escape') { i.value = ''; this.show([]); i.blur(); } });
    this.hits.addEventListener('pointerdown', e => { const li = e.target.closest('li[data-i]'); if (li) { e.preventDefault(); this.go(this.L[+li.dataset.i]); } });
    this.card.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; b.blur(); if (b.dataset.do === 'x') this.clear(); if (b.dataset.do === 'door') this.door(); if (b.dataset.do === 'view') this.fly(this.now); });
    document.addEventListener('pointerlockchange', () => document.querySelector('#dot').classList.toggle('on', !!document.pointerLockElement));
  }
  async start() {
    const d = this.d = JSON.parse(new TextDecoder().decode(await gunzip(BASE + 'tiles/find.bin'))); let k = 0; d.start = d.count.map(c => { const s = k; k += c; return s; }); d.start.push(k); d.sw = d.streets.map(s => [words(s), ALIAS[s] ? words(ALIAS[s]) : null]); d.pw = d.places.map(p => words(p[0]));
    this.own = new Map(); for (let i = 0; i < d.b.length; i++) (this.own.get(d.b[i]) || this.own.set(d.b[i], []).get(d.b[i])).push(i); this.names = new Map(); d.places.forEach((p, i) => { if (p[1] >= 0) (this.names.get(p[1]) || this.names.set(p[1], []).get(p[1])).push(i); }); this.el.classList.add('on');
  }
  focus() { this.input.focus(); this.input.select(); }
  street(i) { let a = 0, b = this.d.streets.length; while (b - a > 1) { const m = (a + b) >> 1; this.d.start[m] <= i ? a = m : b = m; } return a; }
  addr(i) { return this.d.hn[i] + ' ' + this.d.streets[this.street(i)]; }
  // every typed word must start a word of the name, in order; returns a score (lower is better) or -1
  static match(q, w) { let at = 0, s = 0; for (let i = 0; i < q.length; i++) { let j = at; const last = i === q.length - 1, num = /^\d+$/.test(q[i]); while (j < w.length && !(w[j] === q[i] || (!(num && !last) && w[j].startsWith(q[i])))) j++; if (j === w.length) return -1; s += (j - at) * 2 + (w[j] === q[i] ? 0 : 1); at = j + 1; } return s + (w.length - at) * .5; }
  search(text) {
    const d = this.d, q = words(text); if (!d || !q.length) return []; if (q.length > 1 && /^\d+$/.test(q.at(-1)) && !/^\d/.test(q[0]) && !/^[ewns]$/.test(q.at(-2)) && !/^(ave|pier|ps|is)$/.test(q.at(-2))) q.unshift(q.pop()); /* "Broadway 1501" */ const out = [], rank = Q => { const L = []; d.sw.forEach((w, i) => { let s = Find.match(Q, w[0]); if (w[1]) { const t = Find.match(Q, w[1]); if (t >= 0 && (s < 0 || t < s)) s = t + .4; } if (s >= 0) L.push([s, i]); }); return L.sort((a, b) => a[0] - b[0] || d.count[b[1]] - d.count[a[1]]).slice(0, 10); };
    if (/^\d/.test(q[0]) && q.length > 1) { const n = parseInt(q[0]), rest = /^(\d+\/\d+|rear)$/.test(q[1]) ? q.slice(2) : q.slice(1), full = rest.length < q.length - 1 ? q[0] + ' ' + q[1] : q[0]; if (rest.length) for (const [s, i] of rank(rest)) {
      let best = -1, bs = 1e9; for (let k = d.start[i]; k < d.start[i + 1]; k++) { const h = d.hn[k].toLowerCase(), m = /^(\d+)[^-]*(?:-(\d+))?/.exec(h); if (!m) continue; const a = +m[1], b = +(m[2] || a), e = h === full ? 0 : a === n ? .3 : n > a && n <= b && (n - a) % 2 === 0 ? .4 : 5 + Math.abs(a - n) * .5 + ((a - n) % 2 ? 3 : 0); if (e < bs) { bs = e; best = k; } }
      if (best >= 0 && bs < 30) out.push({ s: s + bs, k: best, t: this.addr(best), u: bs >= 5 ? 'Nearest number to ' + full : this.title(d.b[best], best) }); } }
    for (const [s, i] of rank(q)) { const m = (d.start[i] + d.start[i + 1]) >> 1; out.push({ s: s + (d.count[i] < 4 ? 4 : 1.2), k: m, st: i, t: d.streets[i], u: 'Street' }); }
    d.pw.forEach((w, i) => { const s = Find.match(q, w); if (s >= 0) out.push({ s: s + (d.places[i][1] < 0 ? 1.5 : 1 - Math.min(1.4, this.app.table[d.places[i][1] * 12 + 10] / 260)) - (/(Building|Terminal|Cathedral|Museum|Tower)$/.test(d.places[i][0]) ? .7 : 0), p: i, t: d.places[i][0], u: d.places[i][1] >= 0 ? this.main(d.places[i][1]) : 'Place' }); });
    const seen = new Set(); return out.sort((a, b) => a.s - b.s).filter(o => { const k = o.t + '|' + (o.st ?? ''); return !seen.has(k) && seen.add(k); }).slice(0, 8);
  }
  main(b) { const m = this.d.main[b]; return m >= 0 ? this.addr(m) : this.d.extra[b] || 'Building'; }
  title(b) { const n = this.names.get(b); return n ? this.best(b) : ''; }
  best(b) { const L = (this.names.get(b) || []).map(i => this.d.places[i][0]); return L.find(s => /^(The )?[^,]*(Building|Cathedral|Terminal|Center|Tower|Church|Museum|Library|Hall|Theatre|Theater)$/.test(s)) || L[0] || ''; }
  show(L) { this.L = L; this.sel = 0; const none = !L.length && this.input.value.trim().length > 2 && document.activeElement === this.input && this.d; this.hits.innerHTML = L.map((o, i) => `<li role="option" id="hit${i}" data-i="${i}">${esc(o.t)}${o.u ? `<small>${esc(o.u)}</small>` : ''}</li>`).join('') || (none ? '<li class="none">No match in Manhattan. Try a number and street, such as 20 West 34th Street.</li>' : ''); this.input.setAttribute('aria-expanded', !!L.length); this.mark(); }
  mark() { [...this.hits.children].forEach((e, i) => { if (e.dataset.i) e.setAttribute('aria-selected', i === this.sel); if (i === this.sel) e.scrollIntoView({ block: 'nearest' }); }); this.L.length ? this.input.setAttribute('aria-activedescendant', 'hit' + this.sel) : this.input.removeAttribute('aria-activedescendant'); }
  go(o) { const d = this.d; this.input.value = o.t; this.show([]); this.input.blur(); let n;
    if (o.p != null) { const [t, b, x, y] = d.places[o.p]; n = { b, x, y, name: t }; } else n = { b: o.st != null ? -1 : d.b[o.k], x: d.x[o.k], y: d.n[o.k], k: o.k, name: o.st != null ? o.t : null };
    this.now = n; this.info(n); this.app.ctl.keys.classList.add('off'); this.fly(n); }
  info(n) {
    const { b } = n, d = this.d, T = this.app.table; U.pick.value = b; this.glow = b >= 0 ? 1 : 0; this.shown = 0; this.card.hidden = false; const x = '<button class="x" data-do="x" aria-label="Close">×</button>';
    if (b < 0) { this.card.innerHTML = `${x}<h2>${esc(n.name)}</h2><button data-do="view">Show again</button>`; return; }
    const [g, top, fl, , y0] = T.subarray(b * 12, b * 12 + 12), h = T[b * 12 + 10], tip = top - g, y = d.year[b] || y0, addr = n.k != null ? this.addr(n.k) : this.main(b), name = b === LIBERTY ? 'Statue of Liberty' : n.name || this.best(b), more = (this.own.get(b) || []).map(i => this.addr(i)).filter(a => a !== addr), m = v => `${v < 20 ? v.toFixed(1) : Math.round(v)} m (${Math.round(v / .3048).toLocaleString('en-US')} ft)`;
    const R = b === LIBERTY ? [['Height', `${m(92.99)} to the torch`], ['Statue', m(46.05)], ['Built', 1886]] : [['Height', m(h) + (tip > h + 6 ? `, ${m(tip)} to the tip` : '')], ['Floors', fl >= 1 && !d.year[b] ? Math.round(fl) : null], ['Built', y > 1600 ? y : 'Not recorded'], ['Use', USE[d.cls[b]]], ['Also', more.length ? esc(more.slice(0, 3).join(', ')) + (more.length > 3 ? ` and ${more.length - 3} more` : '') : null]].filter(r => r[1] != null);
    this.card.innerHTML = `${x}<h2>${esc(name || addr)}</h2>${name ? `<p class="sub">${esc(addr)}</p>` : ''}<dl>${R.map(r => `<dt>${r[0]}</dt><dd>${r[1]}</dd>`).join('')}</dl><button data-do="view">Show building</button><button data-do="door">Stand outside</button>`;
  }
  clear() { this.card.hidden = true; this.glow = 0; this.now = null; this.want = null; this.stop(); }
  // which building does a ray meet first?
  pick(o, dir, far = 4000) { const T = this.app.tiles.T, L = []; for (const t of T.values()) if (t.st === 2 && t.bm) L.push(t.bm); const r = this.ray ||= new THREE.Raycaster(); r.set(o, dir); r.near = 0; r.far = far; const h = r.intersectObjects(L, false)[0]; return h && { d: h.distance, p: h.point, b: Math.round(h.object.geometry.attributes.p4.array[h.face.a * 4 + 3]) + 32767 }; }
  click(px, py) {
    if (!this.d) return; const c = this.app.cam, v = V(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2, .5).unproject(c).sub(c.position).normalize(), h = this.pick(c.position, v), gnd = h && this.blocked(c.position, v, h.d); if (!h || gnd) { if (this.now) this.clear(); return; }
    this.now = { b: h.b, x: h.p.x, y: -h.p.z, hit: true }; this.info(this.now);
  }
  blocked(o, v, far) { for (let s = 20; s < far - 5; s += Math.max(12, s * .02)) { const y = o.y + v.y * s; if (y < 60 && y < this.app.tiles.height(o.x + v.x * s, o.z + v.z * s) - 1) return true; } return false; }
  stop() { this.path = null; }
  loaded(x, z) { for (const t of this.app.tiles.T.values()) if (Math.abs(x - t.cx) <= 256 && Math.abs(z - t.cz) <= 256) return t.st === 2; return true; }
  fly(n) { // provisional target first; the final viewpoint is chosen once the tile around the building is in memory
    this.glow = n.b >= 0 ? 1 : 0; this.shown = 0; const { b } = n, d = this.d, T = this.app.table, bx = b >= 0 ? d.bx[b] : n.x, bz = b >= 0 ? -d.bn[b] : -n.y, h = b >= 0 ? Math.max(T[b * 12 + 10], 8) : 6, g = b >= 0 ? T[b * 12] : null, dx = n.x - bx, dz = -n.y - bz, az = Math.hypot(dx, dz) > 3 ? Math.atan2(dz, dx) : b >= 0 ? -T[b * 12 + 11] + Math.PI / 2 : Math.PI / 2;
    this.app.ctl.mode = 'fly'; this.app.ctl.vel.set(0, 0, 0); this.app.ctl.label(); this.aim = { b, bx, bz, h, g, az, R: b >= 0 ? Math.max(58, h * 1.45) : 150, i: 0, ok: false }; const lady = b === LIBERTY; if (lady) Object.assign(this.aim, { bx: LIBERTY_AT[0], bz: -LIBERTY_AT[1], h: 93, R: 125, az: .995, ok: true }); /* the survey only has her pedestal; stand off her face */ const to = this.spot(lady ? .06 : b >= 0 ? .95 : .6, 0); this.path = this.leg(to);
  }
  spot(el, da) { const a = this.aim, y = (a.g ?? this.app.tiles.height(a.bx, a.bz)) , ty = y + a.h * (a.h > 90 ? .6 : .5), c = Math.cos(el) * a.R; return { p: V(a.bx + Math.cos(a.az + da) * c, Math.max(y + 4, ty + Math.sin(el) * a.R), a.bz + Math.sin(a.az + da) * c), t: V(a.bx, ty, a.bz) }; }
  leg({ p, t }) { const c = this.app.cam, d = c.position.distanceTo(p), v = t.clone().sub(p).normalize(); return { p0: c.position.clone(), p1: p, r0: [c.rotation.x, c.rotation.y], r1: [Math.asin(v.y), Math.atan2(-v.x, -v.z)], f0: c.fov, s: 0, T: Math.min(6, 1.1 + d / 900), up: d > 250 ? Math.min(500, d * .16) : 0 }; }
  seek() { // tries lower, street-side viewpoints first; keeps the first with the lower, middle and upper building all in sight, else the best one seen
    const a = this.aim, E = [.28, .5, .72, .95, 1.2], A = [0, .4, -.4, .85, -.85, 1.6, -1.6, 3.14]; if (a.i >= E.length * A.length) { a.ok = true; return a.best; }
    const s = this.spot(E[a.i / A.length | 0], A[a.i % A.length]), y = a.g; a.i++; if (this.app.tiles.height(s.p.x, s.p.z) > s.p.y - 2) return null; let n = 0;
    for (const f of [.93, .68, .4]) { const v = V(a.bx, y + a.h * f, a.bz).sub(s.p), L = v.length(), h = this.pick(s.p, v.normalize(), L + 60); if (h && h.b === a.b) n++; else if (n < 1) break; }
    if (n) for (const w of [-1, 1]) { const u = a.az + A[(a.i - 1) % A.length], v = V(a.bx - Math.sin(u) * a.R * .14 * w, y + a.h * .6, a.bz + Math.cos(u) * a.R * .14 * w).sub(s.p), L = v.length(), h = this.pick(s.p, v.normalize(), L * .8); if (!h) n++; } // nothing large standing in front on either side
    if (n > (a.n || 0)) { a.n = n; a.best = s; } if (n === 5) { a.ok = true; return s; } return null;
  }
  door() { // walk mode on the pavement in front of the address
    const n = this.now; if (!n || n.b < 0) return; const d = this.d, c = this.app.cam, k = n.k ?? d.main[n.b], x = k >= 0 ? d.x[k] : n.x, z = k >= 0 ? -d.n[k] : -n.y; this.stop(); this.app.ctl.mode = 'fly'; const bx = d.bx[n.b], bz = -d.bn[n.b], a = Math.hypot(x - bx, z - bz) > 3 ? Math.atan2(z - bz, x - bx) : 0;
    c.position.set(x, this.app.tiles.height(x, z) + 40, z); this.want = { x, z, a, t: 0 }; this.glow = 0;
  }
  stand({ x, z, a }) { const ctl = this.app.ctl, c = this.app.cam, b = this.now.b; for (let r = 5; r <= 60; r += 3) for (const da of [0, .35, -.35, .8, -.8, 1.57, -1.57, 2.4, -2.4, 3.14]) { const X = x + Math.cos(a + da) * r, Z = z + Math.sin(a + da) * r; if (!ctl.open(X, Z)) continue; c.position.set(X, this.app.tiles.height(X, Z) + 1.7, Z); const v = V(x - X, 0, z - Z).normalize(), h = this.pick(c.position, v, r + 30); if (!h || h.b !== b || h.d < 3) continue; c.rotation.set(.22, Math.atan2(-v.x, -v.z), 0); ctl.toggle(); return true; } return false; }
  update(dt) {
    if (this.path) this.shown = 0; else if (this.glow && (this.shown += dt) > 7) this.glow = 0; // the tint has done its job once the visitor has seen it
    U.pickA.value += ((this.glow ? .62 + .38 * Math.cos(U.time.value * 2.4) : 0) * (this.path ? 1 : .8) - U.pickA.value) * Math.min(1, dt * 4); const c = this.app.cam, w = this.want; if (w) { w.t += dt; if (this.loaded(w.x, w.z) || w.t > 8) { this.want = null; if (this.now && !this.stand(w)) this.fly(this.now); } return; }
    const a = this.aim, q = this.path; if (!q) return; if (!a.ok && a.b >= 0 && this.loaded(a.bx, a.bz)) { const s = this.seek(); if (s) { this.path = Object.assign(this.leg(s), { up: 0, T: Math.max(1.6, (1 - q.s) * q.T) }); this.path.up = Math.min(120, this.path.p0.distanceTo(s.p) * .1); return; } } if (a.b < 0) a.ok = true;
    q.s = Math.min(1, q.s + dt / q.T); const e = q.s * q.s * q.s * (q.s * (q.s * 6 - 15) + 10); c.position.lerpVectors(q.p0, q.p1, e); c.position.y += Math.sin(Math.PI * e) * q.up; const k = Math.min(1, e * 1.25); c.rotation.set(q.r0[0] + (q.r1[0] - q.r0[0]) * k, q.r0[1] + wrap(q.r1[1] - q.r0[1]) * k, 0); if (Math.abs(q.f0 - 60) > .1) { c.fov = q.f0 + (60 - q.f0) * e; c.updateProjectionMatrix(); } if (q.s >= 1 && a.ok) this.path = null;
  }
}
