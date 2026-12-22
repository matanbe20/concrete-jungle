// CC0 materials from Poly Haven -> KTX2 (UASTC/ETC1S) texture arrays, 512px layers with mips
import fs from 'node:fs'; import path from 'node:path';
export const FACADE = ['red_brick', 'brick_wall_006', 'large_sandstone_blocks_01', 'concrete_wall_006', 'brown_brick_02', 'beige_wall_001', 'painted_brick', 'concrete_panels'];
export const GROUND = ['asphalt_02', 'concrete_pavers_02', 'concrete_floor_worn_001', 'aerial_grass_rock', 'gravel_concrete_02', 'bitumen', 'forrest_ground_01', 'rusty_metal_02'];
const UA = { 'user-agent': 'manhattan3d-pipeline' }; const D = 'data/raw/tex'; const miss = [];
await Promise.all([...FACADE, ...GROUND].map(async n => {
  if (fs.existsSync(`${D}/${n}_nor.jpg`)) return; const r = await fetch(`https://api.polyhaven.com/files/${n}`, { headers: UA }); if (!r.ok) return miss.push(n); const j = await r.json();
  for (const [k, s] of [['Diffuse', 'diff'], ['arm', 'arm'], ['nor_gl', 'nor']]) { const f = j[k]?.['1k']?.jpg; if (!f) { miss.push(n + ':' + k); continue; } fs.writeFileSync(`${D}/${n}_${s}.jpg`, Buffer.from(await (await fetch(f.url, { headers: UA })).arrayBuffer())); }
}));
console.log('missing', miss, 'files', fs.readdirSync(D).length);
// albedo is normalised to mean 0.5 so the shader can multiply in a per-building / per-surface colour
import sharp from 'sharp'; import { encodeToKTX2 } from 'ktx2-encoder';
const O = 'public/tex'; fs.mkdirSync(O, { recursive: true });
async function layer(n, kind) {
  const { data, info } = await sharp(`${D}/${n}_${kind}.jpg`).resize(512, 512).removeAlpha().ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  if (kind === 'diff') { const m = [0, 0, 0]; for (let i = 0; i < data.length; i += 4) for (let c = 0; c < 3; c++) m[c] += data[i + c]; const k = m.map(v => 128 / (v / (data.length / 4))); for (let i = 0; i < data.length; i += 4) for (let c = 0; c < 3; c++) data[i + c] = Math.min(255, data[i + c] * k[c]); }
  const u = await encodeToKTX2(new Uint8Array(data), { isUASTC: true, generateMipmap: true, isNormalMap: kind === 'nor', isSetKTX2SRGBTransferFunc: false, isPerceptual: false, needSupercompression: true, imageDecoder: async b => ({ data: b, width: info.width, height: info.height }) });
  fs.writeFileSync(`${O}/${n}_${kind}.ktx2`, u); return u.length;
}
let tot = 0; for (const n of [...FACADE, ...GROUND]) tot += (await Promise.all(['diff', 'arm', 'nor'].map(k => layer(n, k)))).reduce((a, b) => a + b);
fs.writeFileSync(`${O}/index.json`, JSON.stringify({ facade: FACADE, ground: GROUND })); console.log('ktx2 MB', (tot / 1e6).toFixed(1));
