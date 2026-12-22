import { MeshoptDecoder as D } from 'meshoptimizer';
onmessage = async ({ data: { id, url } }) => {
  try {
    await D.ready; const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status);
    let ab = await r.arrayBuffer(); const m = new Uint8Array(ab, 0, 2); if (m[0] === 0x1f && m[1] === 0x8b) ab = await new Response(new Blob([ab]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    const n = new DataView(ab).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(ab, 4, n))), base = 4 + n, out = {}, tr = [];
    for (const [k, b] of Object.entries(h.b)) {
      const src = new Uint8Array(ab, base + b.o, b.l); let a;
      if (b.s) { a = new Uint8Array(b.n * b.s); D.decodeVertexBuffer(a, b.n, b.s, src); }
      else if (b.c) { a = src.slice(); }
      else { a = new Uint8Array(b.n * 4); D.decodeIndexBuffer(a, b.n, 4, src); }
      out[k] = a.buffer; tr.push(a.buffer);
    }
    postMessage({ id, h, out }, tr);
  } catch (e) { postMessage({ id, err: String(e) }); }
};
