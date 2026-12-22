// node tools/errors.mjs : load the page and print its errors and warnings
import { chromium } from 'playwright';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--enable-unsafe-webgpu', '--enable-gpu', '--use-angle=d3d11', '--ignore-gpu-blocklist'] }), p = await b.newPage(), S = new Set(), log = s => { s = s.slice(0, 700); if (!S.has(s) && S.size < 12) { S.add(s); console.log(s); } };
p.on('pageerror', e => log('ERROR ' + e.stack)); p.on('console', m => m.type() !== 'log' && m.type() !== 'debug' && log(m.type() + ' ' + m.text())); p.on('requestfailed', r => log('failed ' + r.url()));
await p.goto('http://localhost:5178/?pr=1&v=fifth'); await p.waitForFunction(() => window.app?.ready, null, { timeout: 30000 }).then(() => p.waitForTimeout(1500)).catch(() => log('never became ready')); await b.close();
