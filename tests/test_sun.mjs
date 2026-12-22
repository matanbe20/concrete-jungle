// Known values: solstice / equinox noon altitude = 90 - lat +- declination; NYC sunrise / sunset from published tables (altitude -0.833)
import { sunDirection, nyDate } from '../src/sun.js'; let bad = 0; const D = 180 / Math.PI;
const max = (y, m, d) => { let b = { alt: -9 }; for (let h = 10; h < 15; h += 1 / 60) { const s = sunDirection(nyDate(y, m, d, h)); if (s.alt > b.alt) b = s; } return b; };
const near = (n, a, b, t) => { const ok = Math.abs(a - b) <= t; bad += !ok; console.log(ok ? 'PASS' : 'FAIL', n, a.toFixed(2), 'expected', b); };
near('summer solstice noon altitude', max(2026, 6, 21).alt * D, 72.69, .1); near('winter solstice noon altitude', max(2026, 12, 21).alt * D, 25.81, .1); near('noon azimuth', max(2026, 12, 21).az * D, 180, .5);
const cross = (y, m, d, a, b) => { for (let h = a; h < b; h += 1 / 240) { const p = sunDirection(nyDate(y, m, d, h)).alt * D + .833, q = sunDirection(nyDate(y, m, d, h + 1 / 240)).alt * D + .833; if (p * q <= 0) return h; } };
near('sunrise 21 Jun (05:25 EDT)', cross(2026, 6, 21, 3, 9), 5.417, .04); near('sunset 21 Jun (20:31 EDT)', cross(2026, 6, 21, 17, 23), 20.517, .04); near('sunset 21 Dec (16:32 EST)', cross(2026, 12, 21, 14, 19), 16.533, .04);
process.exit(bad ? 1 : 0);
