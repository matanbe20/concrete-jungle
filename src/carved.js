// Figures carved by workers while the page stays free
const LIST = [['library.lion'], ['library.figure', 1], ['washington.peace'], ['washington.war'], ['quarters.figure', 0], ['terminal.mercury'], ['library.figure', -1], ['washington.victory'], ['quarters.figure', 1], ['washington.attendant', 1], ['washington.eagle'], ['quarters.figure', 2], ['washington.attendant', -1], ['duffy.father'], ['herald.minerva'], ['herald.ringer'], ['terminal.seated', 0], ['terminal.seated', 1], ['terminal.eagle'], ['terminal.man']];
const M = new Map(), key = (id, arg) => id + '/' + (arg ?? ''), rows = a => Array.from({ length: a.length / 3 }, (_, i) => [a[i * 3], a[i * 3 + 1], a[i * 3 + 2]]);
export const carved = (id, arg) => { const g = M.get(key(id, arg)); if (!g) throw new Error('not carved: ' + key(id, arg)); return g; };
export function carve(tick, n = 3) {
  let left = LIST.length; return Promise.all(Array.from({ length: n }, (_, k) => new Promise((ok, no) => { const L = LIST.filter((_, i) => i % n === k), w = new Worker(new URL('./figworker.js', import.meta.url), { type: 'module' }); let d = 0; w.onerror = e => no(new Error('figures: ' + e.message)); w.onmessage = ({ data: g }) => { M.set(key(g.id, g.arg), { P: rows(g.P), N: rows(g.N), T: g.T }); left--; tick?.(1 - left / LIST.length); if (++d === L.length) { w.terminate(); ok(); } }; w.postMessage(L); })));
}
