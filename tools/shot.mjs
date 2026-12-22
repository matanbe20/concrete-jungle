// node tools/shot.mjs out-prefix view[,view] [query] [w h]
import { chromium } from 'playwright'; import fs from 'node:fs';
const [, , pre = 'shot', views = 'topofrock', query = '', w = 1920, h = 1080] = process.argv; fs.mkdirSync('shots', { recursive: true });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-webgpu', '--enable-gpu', '--use-angle=d3d11', '--disable-gpu-vsync', '--disable-frame-rate-limit', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1 }); const log = []; p.on('console', m => { if (['error', 'warning'].includes(m.type())) log.push(m.text().slice(0, 600)); }); p.on('pageerror', e => log.push('PAGE ' + e.message));
const vs = views.split(','); await p.goto(`${process.env.APP_URL || 'http://localhost:5178/'}?pr=1&v=${vs[0]}&${query}`); const ok = await p.waitForFunction(() => globalThis.app?.ready || globalThis.__err?.length, null, { timeout: 50000 }).then(() => 1, () => 0);
console.log('ready', ok, await p.evaluate(() => ({ err: __err, backend: globalThis.app?.backend, tiles: globalThis.app?.tiles?.done, msg: document.querySelector('#msg').textContent })));
if (ok) await p.addStyleTag({ content: '#ui{display:none}' }); if (ok) for (const v of vs) {
  await p.evaluate(v => { app.view(v); app.fps.length = 0; }, v); await p.waitForTimeout(600); await p.waitForFunction(() => !app.tiles.pending, null, { timeout: 20000 }).catch(() => { }); await p.evaluate(v => app.view(v), v); await p.waitForTimeout(1800);
  const s = await p.evaluate(() => { const f = [...app.fps].slice(-100).sort((a, b) => a - b), r = app.renderer.info; return { ms50: f[f.length >> 1]?.toFixed(1), ms95: f[Math.floor(f.length * .95)]?.toFixed(1), calls: r.render.drawCalls, tris: r.render.triangles, geo: r.memory.geometries, tex: r.memory.textures, tilesMB: (app.tiles.bytes / 1e6).toFixed(0) }; }); await p.screenshot({ path: `shots/${pre}_${v}.png` }); console.log(v, JSON.stringify(s));
}
console.log([...new Set(log)].slice(0, 12).join('\n')); await b.close();
