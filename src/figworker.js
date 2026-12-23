import * as F from './figures.js';
const flat = L => { const a = new Float32Array(L.length * 3); L.forEach((p, i) => a.set(p, i * 3)); return a; };
onmessage = ({ data }) => { for (const [id, arg] of data) { const [m, n] = id.split('.'), G = F[m][n](arg), P = flat(G.P), N = flat(G.N), T = Uint32Array.from(G.T); postMessage({ id, arg, P, N, T }, [P.buffer, N.buffer, T.buffer]); } };
