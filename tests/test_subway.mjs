// Subway stairs (places: test_subway_places.py): a real hole in the pavement, steps one can walk down and up again, pedestrians kept out.
import { chromium } from 'playwright';
const URL = process.env.APP_URL || 'http://localhost:5178/'; let bad = 0; const ok = (n, v, m = '') => { console.log(v ? 'PASS' : 'FAIL', n, m); if (!v) bad++; };
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-webgpu', '--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: 1280, height: 720 } }), err = []; p.on('pageerror', e => err.push(e.message));
await p.goto(URL + '?pr=1'); await p.waitForFunction(() => window.app?.ready, null, { timeout: 90000 });
const S = await p.evaluate(() => app.subway.S.map(s => ({ x: s.x, z: s.z, c: s.c, s: s.s, w: s.w, y: s.y, n: app.subway.names[s.k] }))); ok('stairs on the map', S.length > 550, S.length);
const go = async s => { await p.evaluate(s => { app.ctl.mode = 'fly'; app.ctl.vel.set(0, 0, 0); app.cam.position.set(s.x - s.c * 6, s.y + 3, s.z - s.s * 6); app.cam.lookAt(s.x + s.c * 3, s.y, s.z + s.s * 3); app.cam.rotation.reorder('YXZ'); }, s); await p.waitForFunction(s => { const t = app.tiles.T.get(Math.floor(s.x / 512) + '_' + Math.floor(-s.z / 512)); return t?.st === 2 && app.subway.live?.some(q => q.x === s.x && q.z === s.z); }, s, { timeout: 40000 }); await p.waitForTimeout(400); };
const pick = ['Times', '8 St', '18 St', 'Astor', '125 St', 'Wall', 'Inwood', 'Canal', '59 St-Col', 'Houston'].map(n => S.find(s => s.n.startsWith(n))).filter(Boolean); let holes = [], walks = [];
for (const s of pick) {
  await go(s); const r = await p.evaluate(s => { const D = app.cam.position.clone().set(0, -1, 0), at = (u, v) => { const o = app.cam.position.clone().set(s.x + s.c * u - s.s * v, s.y + 2.5, s.z + s.s * u + s.c * v), g = app.ctl.hit(o, D, 6, 'gm'); return g ? +(g.point.y - s.y).toFixed(2) : null; }; return { in: [at(.5, 0), at(2.5, .3), at(4.6, -.3)], out: [at(-1.2, 0), at(2.5, s.w / 2 + .9)] }; }, s);
  if (r.in.some(v => v !== null)) holes.push(s.n + ' covered ' + r.in); if (r.out.every(v => v === null)) holes.push(s.n + ' no pavement round it');
}
ok('open holes with pavement round them', !holes.length, holes.join('; ') || pick.length + ' checked');
for (const s of pick.slice(0, 4)) {
  await go(s); const r = await p.evaluate(async s => { const c = app.ctl, P = app.cam.position, foot = () => P.y - 1.7 - s.y, wait = n => new Promise(r => { let t = 0, l = performance.now(); const f = () => { const q = performance.now(); t += Math.min(q - l, 100); l = q; t < n ? requestAnimationFrame(f) : r(); }; requestAnimationFrame(f); }); /* the app's own time: slow frames count for at most 0.1 s there */ c.mode = 'walk'; P.set(s.x - s.c * 1.5, s.y + 1.7, s.z - s.s * 1.5); app.cam.rotation.set(0, Math.atan2(-s.c, -s.s), 0); const o = [foot()]; c.k.add('KeyW'); await wait(3600); o.push(foot()); c.k.clear(); await wait(300); c.k.add('KeyS'); await wait(3600); c.k.clear(); o.push(foot()); // then from the side: the railing holds
    P.set(s.x + s.c * 2.5 - s.s * (s.w / 2 + 1.1), s.y + 1.7, s.z + s.s * 2.5 + s.c * (s.w / 2 + 1.1)); app.cam.rotation.set(0, Math.atan2(-s.s, s.c), 0); c.k.add('KeyW'); await wait(1500); c.k.clear(); o.push(foot()); c.mode = 'fly'; return o.map(v => +v.toFixed(2)); }, s);
  walks.push([s.n, ...r]);
}
ok('one can walk down to the landing', walks.every(w => w[2] < -3), JSON.stringify(walks)); ok('and up again', walks.every(w => w[3] > -.4 && w[3] < .5)); ok('the railing holds from the side', walks.every(w => w[4] > -.5));
await go(pick[0]); await p.waitForTimeout(6000); const inn = await p.evaluate(() => { let n = 0, k = 0; const L = app.people.A; for (const q of L) { const { x, z } = q; if (x === undefined || !q.sure) continue; n++; for (const s of app.subway.live) { const [u, v] = app.subway.local(s, x, z); if (u > .1 && u < 5 && Math.abs(v) < .85) k++; } } return [n, k]; });
if (inn[0]) ok('no pedestrian over an opening', !inn[1], inn.join(' people, inside: ')); else console.log('SKIP pedestrians: list not readable');
ok('no page errors', !err.length, err.slice(0, 2).join(' | ')); await b.close(); process.exit(bad ? 1 : 0);
