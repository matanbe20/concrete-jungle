// One material for every building. Window grid comes from the real floor count; glass is interior-mapped.
import { houseColor } from './rowhouse.js'; import * as THREE from 'three/webgpu'; import { CATHEDRAL } from './cathedral.js'; import { FLATIRON } from './flatiron.js'; import { MOMA_TOWER, ONE57, CURVES, G57 } from './row.js'; import { BOOTH } from './duffy.js'; import { TERMINAL, terminalShift } from './terminal.js';
import { h1, pulse, sparkle } from './pattern.js'; import { ONE_WTC } from './onewtc.js'; import { INTREPID } from './hudson.js'; import { OCULUS, ARTS } from './wtc.js'; import { BENNETT } from './herald.js'; import { MACYS, MACYS_CORNER, macysShift } from './macys.js'; import { MET, metShift } from './met.js'; import { EMPIRE } from './empire.js'; import { LIBRARY, libraryShift } from './library.js'; import { ARCH } from './washington.js'; import { CHRYSLER, CROWN_Y } from './chrysler.js'; import { LIBERTY } from './liberty.js';
import { Fn, If, attribute, positionLocal, positionGeometry, normalGeometry, texture, textureLoad, ivec2, int, vec2, vec3, vec4, float, floor, fract, mix, step, smoothstep, clamp, max, min, abs, sin, exp, dot, normalize, reflect, cameraPosition, positionWorld, cameraViewMatrix, fwidth, varying, faceDirection, select, hash, mx_noise_float, pow, property, vec3 as v3 } from 'three/tsl';
import { output, dFdx, dFdy } from 'three/tsl'; import { shopSigns } from './signs.js'; import { U } from './env.js'; import { skyVis, lampLight } from './sky_occ.js'; import { mirrored } from './mirror.js'; import { screenLight } from './screenlight.js';
// per style: bay width, window half-width, sill, head (fractions of a storey), recess, texture layer, sash type
//            brownstone tenement prewar castiron curtain postwar deco glassres civic industrial
const S = {
  bay:   [1.85, 2.25, 2.55, 2.10, 1.55, 3.40, 2.45, 2.90, 3.60, 3.60, 4.75, 2.55, 2.45],
  half:  [.255, .235, .255, .385, .475, .330, .230, .455, .260, .400, .335, .27, .235],
  sill:  [.20, .24, .24, .16, .05, .27, .22, .07, .20, .18, .165, .16, .22],
  head:  [.84, .80, .82, .88, .96, .80, .84, .94, .84, .86, .835, .86, .84],
  deep:  [.24, .20, .24, .38, .05, .14, .28, .08, .40, .26, .55, .30, .24],
  layer: [2, 0, 1, 5, 7, 1, 2, 3, 2, 4, 3, 2, 1],
};
const pal = [ // linear-ish wall colours; two alternates per style, blended by the building seed
  [[.235, .125, .085], [.33, .20, .135]], [[.33, .115, .075], [.43, .27, .17]], [[.50, .40, .28], [.36, .185, .12]], [[.62, .58, .50], [.48, .43, .37]], [[.10, .115, .125], [.32, .33, .33]],
  [[.52, .47, .40], [.36, .20, .145]], [[.55, .48, .38], [.44, .33, .235]], [[.42, .43, .43], [.17, .18, .19]], [[.58, .53, .44], [.48, .42, .34]], [[.40, .23, .155], [.50, .42, .32]], [[.66, .65, .62], [.66, .65, .62]], [[.50, .46, .39], [.50, .46, .39]], [[.60, .59, .56], [.60, .59, .56]]];
// Lower Manhattan's stone, concrete and metal grids (numbers: pipeline/build_looks.py GRID): wall colour, bay width, window half-width, sill, head
//       0 Brookfield Place granite, 1 130 William's dark concrete, 2 1 New York Plaza, 3 33 Thomas (no windows), 4 60 Wall, 5 limestone, 6 buff brick with dark spandrels, 7 black metal, 8 pale frame, 9 375 Pearl's ribs, 10 tan brick, 11 Chelsea Piers' blue steel, 12 white pier sheds, 13 Rockefeller Center limestone, 14 the same with single windows
const GRID = {
  wall: [[.50, .415, .305], [.088, .088, .093], [.37, .325, .26], [.40, .325, .275], [.34, .335, .32], [.63, .595, .53], [.47, .385, .29], [.028, .028, .030], [.56, .52, .455], [.62, .60, .56], [.45, .32, .215], [.125, .185, .285], [.58, .58, .56], [.60, .565, .50], [.60, .565, .50]],
  bay: [2.9, 3.2, 2.6, 7.4, 4.6, 2.7, 2.4, 1.7, 3.0, 3.2, 3.0, 5.4, 6.2, 2.75, 3.3], half: [.30, .37, .31, .1, .44, .25, .25, .42, .38, .17, .27, .40, .44, .26, .215], sill: [.22, .16, .24, .2, .42, .24, .20, .30, .14, .01, .25, .34, .36, .25, .28], head: [.80, .88, .78, .8, .95, .80, .82, .93, .88, .99, .78, .86, .74, .80, .80] };
const pick = (arr, i) => { let n = float(arr[0]); for (let k = 1; k < arr.length; k++) n = select(i.greaterThan(k - .5), float(arr[k]), n); return n; };
const pickC = (arr, i) => { let n = v3(...arr[0]); for (let k = 1; k < arr.length; k++) n = select(i.greaterThan(k - .5), v3(...arr[k]), n); return n; };

// Slow random patches (0..1, mean .5) on groups of panes, at whatever size still shows: blinds, tenants and crooked panes make real glass walls mottled from any distance
const patches = (x, y, w, seed) => { const l = max(w.mul(1.5), 1).log2(), a = floor(l), f = l.sub(a), at = k => { const e = k.exp2(); return fract(sin(floor(x.add(.5).div(e)).mul(12.9898).add(floor(y.add(.5).div(e)).mul(78.233)).add(seed.mul(371.7)).add(k.mul(5.1))).mul(43758.5453)); }; return mix(at(a), at(a.add(1)), f); };
export function buildingTable(buf) { // 3 RGBA32F texels per building
  const n = buf.length / 12, W = 768, H = Math.ceil(n / 256), d = new Float32Array(W * H * 4); d.set(buf);
  const t = new THREE.DataTexture(d, W, H, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t;
}
// Buildings drawn by a hand-made model instead: their surveyed block collapses to a point on the GPU but still stops walkers and clicks
const CA_ = .87455, SA_ = .48494;
const MODELLED = [CATHEDRAL, LIBERTY, FLATIRON, EMPIRE, ARCH, MOMA_TOWER, MACYS_CORNER, BENNETT, BOOTH, ONE_WTC, OCULUS, ARTS, INTREPID];
// One57: walls stop where the curved crowns begin
const cut57 = p => { const h = p.y.mul(32767 / 64).add(256 - G57); let y = h; for (const [a, b] of [...CURVES].reverse()) y = select(h.greaterThan(a), b, y); return vec3(p.x, float(y).add(G57 - 256).div(32767 / 64), p.z); };
export const shownPosition = () => { const id = attribute('p4', 'vec4').w.mul(32767).round().add(32767); let hit = id.equal(MODELLED[0]); for (const b of MODELLED.slice(1)) hit = hit.or(id.equal(b)); const top = id.equal(CHRYSLER).and(positionLocal.y.greaterThan((CROWN_Y - 256) * 64 / 32767)); /* only its crown is replaced */ return select(hit, vec3(0), select(top, vec3(positionLocal.x, (CROWN_Y - 256) * 64 / 32767, positionLocal.z), select(id.equal(MET), metShift(positionLocal), select(id.equal(LIBRARY), libraryShift(positionLocal), select(id.equal(MACYS), macysShift(positionLocal), select(id.equal(ONE57), cut57(positionLocal), select(id.equal(TERMINAL), terminalShift(positionLocal), positionLocal))))))); };
export function facadeMaterial(tex, table) {
  const shops = shopSigns();
  const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide });
  const chosen = varying(step(abs(attribute('p4', 'vec4').w.mul(32767).round().add(32767).sub(U.pick)), .5)).setInterpolation('flat', 'either').mul(U.pickA); // the building the visitor searched for or clicked
  const pw = attribute('p4', 'vec4'), id = pw.w.mul(32767).round().add(32767), tx = int(id.mod(256)).mul(3), ty = int(floor(id.div(256)));
  const A = varying(textureLoad(table, ivec2(tx, ty)), 'vA').setInterpolation('flat', 'either'), B = varying(textureLoad(table, ivec2(tx.add(1), ty)), 'vB').setInterpolation('flat', 'either'), C = varying(textureLoad(table, ivec2(tx.add(2), ty)), 'vC').setInterpolation('flat', 'either');
  const uv = attribute('fuv', 'vec4').mul(65535 / 64), u = varying(uv.x, 'vu'), W = varying(uv.y, 'vW'), wt = varying(uv.z.sub(32), 'vt'), blind = varying(uv.w.sub(32), 'vbl');
  const nW = varying(normalGeometry, 'vN');
  const col = property('vec3', 'fCol'), rough = property('float', 'fR'), metal = property('float', 'fM'), emi = property('vec3', 'fE'), nor = property('vec3', 'fN'), aoP = property('float', 'fA'), cvP = property('float', 'fCv');
  const surf = Fn(() => {
    const P = positionWorld, N = normalize(nW).toVar(), ground = A.x, style = A.w.round(), rowh = style.lessThan(.5).and(B.z.lessThan(.5)).and(C.z.greaterThan(7.5)), /* pipeline/build_details.py counts storeys the same way */ floors = select(rowh, C.z.sub(2.35).div(3.45).round().max(1).add(1), max(A.z, 1)), year = B.x, seed = B.y, retail = B.z, use = B.w, H = C.z;
    const V = normalize(cameraPosition.sub(P)), dist = cameraPosition.sub(P).length(), back = faceDirection.lessThan(0);
    const grid = C.y.sub(140).round(), gridded = grid.greaterThan(-.5), pickG = (k, was) => select(gridded, pick(GRID[k], grid), was), wool = C.y.equal(104), wfc = grid.equal(0).and(gridded);
    const layer = pick(S.layer, style), jit = hash(seed.mul(9173.3)), tone = hash(seed.mul(411.7));
    const base = mix(pickC(pal.map(p => p[0]), style), pickC(pal.map(p => p[1]), style), smoothstep(.35, .65, jit)).mul(mix(.78, 1.18, tone)).toVar(); If(gridded, () => { base.assign(pickC(GRID.wall, grid)); }); If(rowh, () => { base.assign(houseColor(seed)); });
    const isWall = W.greaterThan(.001).and(abs(N.y).lessThan(.5));
    cvP.assign(0); col.assign(base); rough.assign(.85); metal.assign(0); emi.assign(vec3(0)); nor.assign(select(back, N.negate(), N)); aoP.assign(skyVis(P.y.sub(ground).add(select(N.y.greaterThan(.5), 6, 0)), 0));
    If(isWall.not(), () => { // roofs: tar, gravel, pavers and light membranes by seed and age
      const ruv = P.xz.div(3.2), g = texture(tex.grounddiff, ruv).depth(int(5)).rgb.mul(2), g2 = mx_noise_float(P.xz.mul(.13)).mul(.5).add(.5);
      const rc = mix(vec3(.085, .083, .08), mix(vec3(.30, .29, .27), vec3(.52, .52, .50), hash(seed.mul(77.7))), step(.42, hash(seed.mul(31.3))));
      col.assign(rc.mul(g.r.mul(.7).add(.3)).mul(mix(.72, 1.08, g2))); rough.assign(mix(.92, .35, U.wet.mul(g2)));
    }).Else(() => {
      const T = normalize(vec3(N.z.negate(), 0, N.x)).negate(), y = P.y.sub(ground), h1f = select(rowh, 2.35, select(retail.greaterThan(.5).and(style.notEqual(0)), H.div(floors).mul(1.22).clamp(3.6, 6.5), H.div(floors)));
      const fh = select(floors.greaterThan(1.5), H.sub(h1f).div(max(floors.sub(1), 1)), H), bw0 = pickG('bay', select(wool, 1.95, 1).mul(select(wool, 1, pick(S.bay, style).mul(mix(.9, 1.12, hash(seed.mul(57.1))))))), n = max(floor(W.div(bw0).add(.35)), 1), bw = W.div(n), slim = W.lessThan(1.3);
      const fy = y.sub(h1f).div(fh), low = y.lessThan(h1f), bx = u.div(bw);
      const glassy = style.equal(4).or(style.equal(7)), isBlind = gridded.and(grid.equal(3)).or(P.y.lessThan(blind)).or(blind.greaterThan(-20).and(floors.lessThan(13)).and(h1(vec2(floor(bx).add(3), seed.mul(613))).greaterThan(.4))).and(glassy.not()).or(slim).or(y.lessThan(-.2));
      // Few glass towers are glass only: many of the 1955-90 ones have stone or metal piers, or bands of windows between solid strips. 1/2: pale/dark piers, 3/4: pale/dark bands, 0: all glass. Well-known towers get their real finish (build_looks.py), the rest one by age
      const fin = C.y.sub(110).round(), known = fin.greaterThan(-.5), kh = hash(seed.mul(263.7)), old = year.lessThan(1990), kd = select(glassy, select(known, floor(fin.div(5)), select(old, select(kh.lessThan(.26), 1, select(kh.lessThan(.42), 2, select(kh.lessThan(.58), 3, select(kh.lessThan(.68), 4, 0)))), select(kh.lessThan(.09), 1, select(kh.lessThan(.15), 2, select(kh.lessThan(.25), 3, 0))))), 0).mul(select(fin.equal(9).and(H.greaterThan(400)).and(abs(N.x.mul(.485).sub(N.z.mul(.875))).greaterThan(.7)), 0, 1)).toVar(), piers = kd.greaterThan(.5).and(kd.lessThan(2.5)), bands = kd.greaterThan(2.5), solidK = kd.greaterThan(.5), paleK = kd.equal(1).or(kd.equal(3));
      const up_ = floor(y.div(34)).mul(.032).min(.13), hw = pickG('half', select(wool, .30, select(piers, mix(.27, .35, hash(seed.mul(13.7))), pick(S.half, style).mul(mix(.92, 1.08, hash(seed.mul(13.7))))))).add(select(wfc, up_, 0)), sill = pickG('sill', select(wool, .17, select(bands, mix(.34, .44, tone), pick(S.sill, style)))).sub(select(wfc, up_.mul(.7), 0)), head = pickG('head', pick(S.head, style)), deep = pick(S.deep, style);
      const wx = clamp(fwidth(bx), 1e-4, 4), wy = clamp(fwidth(fy), 1e-4, 4), near = smoothstep(.5, .16, max(wx, wy));
      const store = retail.greaterThan(.5).and(low), a0 = select(store, float(.5).sub(.46), float(.5).sub(hw)), a1 = a0.oneMinus(), b0 = select(low, select(store, float(.12), float(.28)), sill), b1 = select(low, select(store, float(.78), float(.80)), head), gy = select(low, y.div(h1f), fy);
      const deco = style.equal(6).and(hash(seed.mul(23.9)).greaterThan(.35)).or(style.equal(11)).or(C.y.equal(106)).or(gridded.and(grid.equal(6).or(grid.equal(9)).or(grid.equal(13))));
      const topGap = smoothstep(wt.sub(.9), wt.sub(1.0), P.y), top = wt.sub(P.y);
      const trump = known.and(fin.equal(4)).and(H.greaterThan(202)).and(H.lessThan(204)); const machF = mix(17, 31, hash(seed.mul(97.3))).floor(), louv = select(glassy.and(floors.greaterThan(26)).and(low.not()).and(hash(seed.mul(151.3)).lessThan(.5)).and(trump.not()), pulse(fy.div(machF).add(hash(seed.mul(19.1))), float(0), float(1).div(machF), wy.div(machF)), 0); // a machinery floor with dark louvres every dozen or two storeys
      const cov = pulse(bx, a0, a1, wx).mul(pulse(gy, b0, b1, select(low, clamp(fwidth(y.div(h1f)), 1e-4, 4), wy))).mul(topGap).mul(select(isBlind, 0, 1)).mul(louv.oneMinus()).toVar();
      // masonry
      const muv = vec2(u, P.y).div(select(layer.lessThan(1.5), 2.1, 3.4)), ash = gridded.and(grid.greaterThan(12.5)).or(rowh.and(isBlind.not())), av = P.y.div(.76), ab = vec2(u.div(1.52).add(floor(av).mul(.5)), av), aw = clamp(fwidth(ab), 1e-4, 1), aj = max(smoothstep(vec2(.5).sub(vec2(.004, .008)).sub(aw), vec2(.5).sub(vec2(.002, .004)), abs(fract(ab).sub(.5))).x, smoothstep(vec2(.5).sub(vec2(.004, .008)).sub(aw), vec2(.5).sub(vec2(.002, .004)), abs(fract(ab).sub(.5))).y).mul(smoothstep(.25, .04, max(aw.x, aw.y))), md = select(ash, vec3(h1(floor(ab)).mul(select(rowh, .05, .10)).add(.95).mul(aj.mul(select(rowh, .16, .35)).oneMinus())), texture(tex.facadediff, muv).depth(int(layer)).rgb.mul(2)), arm = select(ash, vec3(1, .78, 0), texture(tex.facadearm, muv).depth(int(layer)).xyz), mn = texture(tex.facadenor, muv).depth(int(layer)).xyz.mul(2).sub(1);
      const big = mx_noise_float(vec2(u.mul(.11).add(seed.mul(100)), P.y.mul(.05))), streak = mx_noise_float(vec2(u.mul(1.7).add(seed.mul(50)), P.y.mul(.07)));
      const wall = base.mul(mix(vec3(1), md, .8)).mul(big.mul(.16).add(1)).mul(streak.mul(.10).add(1)).toVar();
      wall.assign(select(isBlind.and(glassy.not()).and(gridded.not()), mix(wall, vec3(.30, .15, .105).mul(md), .55), wall));
      // stone base, belt courses, sills and lintels, cornice
      const trim = select(rowh, base.mul(1.14), mix(base.mul(1.35).add(.05), vec3(.60, .55, .46), .55)), masonry = select(glassy.or(isBlind), 0, 1);
      const baseC = select(low, 1, 0).mul(select(style.equal(2).or(style.equal(6)).or(style.equal(8)), 1, 0)), sl = pulse(bx, a0.sub(.035), a1.add(.035), wx).mul(max(pulse(gy, b0.sub(.045), b0, wy), pulse(gy, b1, b1.add(.055), wy))).mul(select(style.equal(5), .25, .85));
      const belt = pulse(fy.div(select(floors.greaterThan(9), 6, 100)), float(0), float(.035), wy.div(6)).mul(select(low, 0, 1));
      wall.assign(mix(wall, trim, clamp(baseC.add(sl).add(belt), 0, 1).mul(masonry)));
      wall.assign(mix(wall, vec3(.115, .115, .115).mul(md.r.mul(.4).add(.6)), pulse(bx, a0, a1, wx).mul(select(deco.and(isBlind.not()).and(low.not()), .82, 0)).mul(topGap)));
      If(wool, () => { // Woolworth: cream piers run unbroken from the pavement to the crown, every third one deeper; darker panels between the storeys, pale tracery under each setback
        const strip = pulse(bx, a0.sub(.02), a1.add(.02), wx).mul(select(low, 0, 1)), great = pulse(bx.div(3), float(-.055), float(.055), wx.div(3)).add(pulse(bx.div(3), float(.945), float(1.055), wx.div(3))).min(1), lace = smoothstep(4.4, 4.0, top).mul(pulse(u.div(.65), float(.28), float(.72), clamp(fwidth(u.div(.65)), 1e-4, 4)));
        wall.assign(vec3(.60, .555, .46).mul(md.r.mul(.25).add(.78)).mul(big.mul(.12).add(1)).mul(streak.mul(.10).add(1))); wall.assign(mix(wall, vec3(.33, .30, .245), strip.mul(.85).mul(smoothstep(3.6, 4.0, top)))); wall.mulAssign(great.mul(.16).add(1)); wall.assign(mix(wall, wall.mul(.45), lace.mul(.8))); });
      const corn = smoothstep(1.35, 1.25, top).mul(masonry).mul(select(style.equal(5).or(style.equal(9)).or(style.greaterThan(9.5)), 0, 1)), cy = top;
      const dent = pulse(u.div(.62), float(.25), float(.75), clamp(fwidth(u.div(.62)), 1e-4, 4)).mul(smoothstep(.55, .6, cy)).mul(smoothstep(1.0, .95, cy));
      wall.assign(mix(wall, trim.mul(mix(1.0, .45, dent)).mul(mix(1, .5, smoothstep(1.0, 1.3, cy))), corn));
      // window: shift the lookup along the view ray by the reveal depth so jambs and heads appear
      const vt = vec3(dot(V, T), V.y, max(dot(V, N), .06)), sx = vt.x.div(vt.z).mul(deep).div(bw), sy = vt.y.div(vt.z).mul(deep).div(select(low, h1f, fh));
      const gx = bx.sub(sx), gz = gy.sub(sy), sameX = step(abs(fract(bx).sub(.5)), .5), px = fract(bx).sub(sx), py = fract(gy).sub(sy);
      const inG = smoothstep(a0.sub(wx.mul(.5)), a0.add(wx.mul(.5)), px).mul(smoothstep(a1.add(wx.mul(.5)), a1.sub(wx.mul(.5)), px)).mul(smoothstep(b0.sub(wy.mul(.5)), b0.add(wy.mul(.5)), py)).mul(smoothstep(b1.add(wy.mul(.5)), b1.sub(wy.mul(.5)), py)).mul(sameX).mul(select(gridded.and(grid.equal(1)), smoothstep(1.06, .94, vec2(px.sub(.5).div(hw), max(py.sub(b1.sub(.30)), 0).div(.30)).length()), 1)); // 130 William: arched windows
      const glassK = mix(float(1), inG, near).toVar();
      // sash bars / mullions
      const qx = px.sub(a0).div(a1.sub(a0)), qy = py.sub(b0).div(b1.sub(b0)), fw = float(.045).div(bw.mul(a1.sub(a0))), fz = float(.05).div(fh.mul(b1.sub(b0))), aax = wx.div(a1.sub(a0)), aay = wy.div(b1.sub(b0));
      const edge = max(max(smoothstep(fw.add(aax), fw, qx), smoothstep(fw.add(aax), fw, qx.oneMinus())), max(smoothstep(fz.add(aay), fz, qy), smoothstep(fz.add(aay), fz, qy.oneMinus())));
      const midY = smoothstep(fz.mul(.6).add(aay), fz.mul(.6), abs(qy.sub(.5))).mul(select(glassy.or(style.equal(5)), 0, 1)), midX = smoothstep(fw.mul(.5).add(aax), fw.mul(.5), abs(qx.sub(.5))).mul(select(style.equal(5).and(gridded.not()).or(style.equal(9)).or(style.equal(3)), 1, 0));
      const frame = max(edge, max(midY, midX)).mul(near);
      // interior mapping
      const cell = vec2(floor(bx).add(seed.mul(971)), select(low, float(-1), floor(fy)).add(floor(N.x.mul(3).add(N.z.mul(5))).mul(17))), r0 = h1(cell), r1 = h1(cell.add(31.7)), r2 = h1(cell.add(77.1));
      const rw = bw, rh = select(low, h1f, fh), rd = mix(3.5, 7, r1), o = vec3(px.mul(rw), py.mul(rh), 0), dv = vec3(vt.x.negate(), vt.y.negate(), vt.z);
      const tx_ = select(dv.x.greaterThan(0), rw.sub(o.x), o.x.negate()).div(select(dv.x.greaterThan(0), max(dv.x, 1e-3), min(dv.x, -1e-3))), ty_ = select(dv.y.greaterThan(0), rh.sub(o.y), o.y.negate()).div(select(dv.y.greaterThan(0), max(dv.y, 1e-3), min(dv.y, -1e-3))), tz_ = rd.div(dv.z), tm = max(min(min(tx_, ty_), tz_), 0).mul(.985), hit = o.add(dv.mul(tm));
      const wc = mix(vec3(.55, .50, .43), mix(vec3(.62, .60, .58), vec3(.36, .42, .46), r2), r0), ceil = select(ty_.lessThan(min(tx_, tz_)).and(dv.y.greaterThan(0)), 1, 0), flr = select(ty_.lessThan(min(tx_, tz_)).and(dv.y.lessThan(0)), 1, 0);
      const fur = step(hit.y, rh.mul(.36)).mul(step(.4, h1(floor(vec2(hit.x.mul(1.3), hit.z.mul(.8))).add(cell)))).mul(oneM(ceil));
      const gx_ = floor(vec2(hit.x.add(hit.z.mul(.7)).mul(5.5), hit.y.mul(2.3))), gd = h1(gx_.add(cell.mul(3))), goods = mix(wc.mul(.5), mix(vec3(.42, .30, .22), mix(vec3(.24, .30, .34), vec3(.55, .50, .42), h1(gx_.add(5))), h1(gx_.add(9))), .55).mul(gd.mul(.35).add(.6)), shelf = select(store.and(h1(vec2(floor(bx.div(3)).add(seed.mul(661)), 31)).greaterThan(.55)), near, 0).mul(step(tz_, tm.mul(1.03))).mul(step(hit.y, rh.mul(.62))).mul(oneM(ceil)).mul(oneM(flr)).mul(step(.12, fract(hit.y.mul(2.3))));
      const room0 = mix(mix(mix(wc, vec3(.16, .10, .06), flr), vec3(.8), ceil), vec3(.12, .10, .09), fur).mul(exp(hit.z.mul(-.10))), room = mix(room0, goods, shelf).toVar();
      // goods in the shop window: small things on low glass shelves just behind the pane, now and then a poster on it
      If(store.and(near.greaterThan(.02)), () => { const s0 = h1(vec2(floor(bx.div(3)).add(seed.mul(661)), 31)), S_ = k => fract(s0.mul(k)), dp = o.xy.add(dv.xy.mul(float(.42).div(max(dv.z, .05)))), up = dp.y.sub(rh.mul(.13)).div(.31), rows = floor(S_(17.3).mul(3.6)).add(1);
        If(s0.greaterThan(.22).and(up.greaterThan(0)).and(up.lessThan(rows)).and(dp.x.greaterThan(0)).and(dp.x.lessThan(rw)), () => { const rw_ = floor(up), fy_ = fract(up), cx_ = dp.x.div(mix(.13, .30, S_(29.7))), h = h1(vec2(floor(cx_).add(cell.x.mul(17)), rw_.add(cell.y.mul(3)).add(41))), h2 = fract(h.mul(57.3)), fx_ = fract(cx_);
          const thing = step(h, float(.95).sub(rw_.mul(.10))).mul(step(abs(fx_.sub(.5)), h2.mul(.16).add(.28))).mul(step(fy_, h.mul(9.1).fract().mul(.42).add(.45))), hue = h2.mul(3.7).fract().mul(6.283), tone = vec3(sin(hue), sin(hue.add(2.09)), sin(hue.add(4.19))).mul(mix(.02, .15, S_(41.9).mul(h.mul(3.3).fract().add(.4)))).add(mix(.05, .42, h.mul(5.3).fract())).max(.015).mul(vec3(1.08, .96, .82));
          room.assign(mix(mix(room.mul(.8), vec3(.30, .33, .33), step(fy_, .05).mul(step(.5, rw_))), mix(tone, vec3(.52, .49, .42), step(abs(fy_.sub(.24)), .07).mul(step(.45, h2)).mul(.8)).mul(float(1.12).sub(abs(fx_.sub(.42)).mul(1.9))), thing)); });
        If(o.y.greaterThan(1.05).and(o.y.lessThan(1.91)), () => { const pf = vec2(fract(o.x.div(.62)), o.y.sub(1.05).div(.86)), ph = h1(vec2(floor(o.x.div(.62)).add(cell.x.mul(5)), 3.3)), post = step(.90, ph).mul(step(abs(pf.x.sub(.5)), .33)).mul(step(abs(pf.y.sub(.5)), .38)), text = step(.45, fract(pf.y.mul(6.5))).mul(step(abs(pf.x.sub(.5)), .24)).mul(.55), sheet = mix(vec3(.62, .60, .54), mix(vec3(.62, .46, .06), vec3(.50, .05, .045), step(.96, ph)), step(.933, ph)); room.assign(mix(room, mix(sheet, sheet.mul(.25), text), post)); }); });
      const blindDown = step(hash(seed.mul(3.3)).mul(.3).add(.45), r2), drop = mix(.25, .95, r0), shade = blindDown.mul(smoothstep(drop.oneMinus().sub(.01), drop.oneMinus(), qy)).mul(select(store, 0, 1)).mul(near);
      const inside = mix(room, vec3(.62, .58, .50), shade);
      // lights: share of lit rooms depends on use and hour
      const office = use.greaterThan(1.5), bH = hash(seed.mul(41.3)), bT = hash(seed.mul(87.9)), shopH = h1(vec2(floor(bx.div(3)).add(seed.mul(661)), 53)), hr = U.hour, late = smoothstep(22, 25.5, select(hr.lessThan(8), hr.add(24), hr)), litP = select(store, select(shopH.greaterThan(.14), 1, 0), select(office, mix(.50, .17, late).mul(bH.mul(bH).mul(1.35).add(.30)), mix(.40, .09, late).mul(bH.mul(.8).add(.55)))).mul(select(trump, .45, 1)), floorLit = h1(vec2(cell.y, seed.mul(331))), lit = step(select(office, mix(r0, floorLit, .55), r0), litP);
      const warm = select(store, mix(vec3(1, .70, .42), vec3(1, .93, .84), fract(shopH.mul(7.3))), select(office, mix(vec3(1, .70, .40), vec3(.90, .97, 1), clamp(bT.mul(1.15).add(r1.sub(.5).mul(.35)).sub(.1), 0, 1)), select(r1.greaterThan(.92), vec3(.55, .72, 1), mix(vec3(1, .46, .16), vec3(1, .74, .46), r1)))), br = select(office, mix(.25, 1.45, floorLit.mul(floorLit)).mul(mix(.75, 1.2, r2)), mix(.12, 1.5, r2.mul(r2))), lamp = lit.mul(U.night).mul(select(store, mix(.55, 1.7, fract(shopH.mul(13.7))), br)).add(select(store, .55, 0).mul(U.night.oneMinus()));
      const avgLit = mix(litP.mul(.52).mul(sparkle(floor(bx), floor(fy), max(wx, wy), seed)), lit.mul(br).mul(.80), smoothstep(1.3, .5, max(wx, wy))).mul(U.night);
      const glow = mix(warm.mul(avgLit), inside.mul(warm).mul(lamp).mul(1.45), near);
      const gt = fin.mod(5), gh = select(known, select(gt.lessThan(.5), .1, select(gt.lessThan(1.5), .4, select(gt.lessThan(2.5), .6, select(gt.lessThan(3.5), .8, .99)))), select(old, hash(seed.mul(149.3)).mul(1.14), hash(seed.mul(149.3)))), tintA = select(gh.lessThan(.30), vec3(.066, .076, .084), select(gh.lessThan(.52), vec3(.050, .068, .082), select(gh.lessThan(.66), vec3(.056, .072, .067), select(gh.lessThan(.93), vec3(.088, .094, .098), vec3(.070, .062, .054))))); // gray, blue, green, silver, bronze
      const north = abs(N.x.mul(.485).sub(N.z.mul(.875))), is57 = known.and(fin.equal(1)).and(H.greaterThan(309)).and(H.lessThan(312)), pix = mix(float(.5), step(.52, h1(select(north.greaterThan(.7), vec2(floor(bx), 5), vec2(floor(bx), floor(fy))).add(vec2(seed.mul(91), 0)))), smoothstep(1.6, .5, select(north.greaterThan(.7), wx, max(wx, wy)))), spots = select(is57, pix.mul(1.3).sub(.15), patches(floor(bx), floor(fy), max(wx, wy), seed).mul(.6).add(patches(floor(bx.div(3)), floor(fy.div(5)), max(wx.div(3), wy.div(5)), seed.add(3)).mul(.4))); const gtint = mix(vec3(.034, .038, .041), tintA, select(glassy, 1, 0));
      // coated glass mirrors sky and sunlit city: brighter toward the top, uneven across the face. Same term near and far, so nothing shifts with distance
      const mir = select(glassy, .10, .18).mul(mix(.55, 1.25, smoothstep(0, 160, y))).mul(big.mul(.12).add(1)).mul(mix(.30, .62, hash(seed.mul(71.9)))).mul(mix(1, mix(.45, 1.55, spots), select(glassy, 1, 0))), mirC = mix(tintA.mul(1.5), vec3(.135, .150, .165), .5).mul(mir);
      const gcol = mix(vec3(.36, .34, .31).mul(select(glassy, .27, .20)).mul(mix(vec3(1), tintA.div(dot(tintA, vec3(.333))).pow(vec3(1.5)), select(glassy, 1, 0))), inside.mul(select(glassy, .30, .20)), near).add(gtint.mul(select(glassy, 1.0, .5))).add(mirC), frameC = select(glassy, mix(vec3(.10), vec3(.42), hash(seed.mul(8.8))).mul(select(trump.or(fin.equal(9).and(H.greaterThan(400))), .22, 1)), mix(vec3(.05), vec3(.62, .60, .55), step(.4, hash(seed.mul(19.9)))));
      const open = select(style.equal(10), pulse(H.sub(y).div(fh).div(14), float(12 / 14), float(1), wy.div(14)), 0), core = smoothstep(.34, .30, abs(u.div(W).sub(.5))); /* 432 Park: two storeys in every fourteen are open to the wind, the round core showing */ const jamb = wall.mul(.42), win = mix(jamb, mix(mix(gcol, frameC, frame), mix(vec3(.02), vec3(.20, .195, .185), core), open), glassK), gk = cov.mul(glassK).mul(frame.oneMinus());
      // spandrels on curtain walls
      const sp = select(glassy.and(isBlind.not()), 1, 0), spC = mix(gtint.mul(1.5).add(mirC.mul(1.5)), frameC.mul(mix(vec3(1), tintA.div(max(max(tintA.r, tintA.g), tintA.b)), 1.3)), .40); const pc = select(paleK, mix(vec3(.43, .40, .345), vec3(.33, .34, .35), step(.55, hash(seed.mul(8.8)))), mix(vec3(.052, .046, .040), vec3(.095, .078, .062), hash(seed.mul(8.8)))).mul(big.mul(.14).add(1)).mul(streak.mul(.08).add(1)), pierC = mix(pc, mix(gtint.mul(1.2), pc, .35), select(piers, pulse(bx, a0, a1, wx), 0)); wall.assign(mix(wall, mix(select(solidK, pierC, spC), mix(pc.mul(.5).add(vec3(.05, .051, .053)), vec3(.035), pulse(fy.mul(11), float(0), float(.45), wy.mul(11))), louv.mul(.72)), sp.mul(topGap)));
      const ao = mix(1, .72, smoothstep(3, 0, y)).mul(mix(1, arm.x, .6));
      col.assign(mix(wall.mul(ao), win, cov)); rough.assign(mix(mix(arm.y, select(solidK, .62, .28), sp), mix(.16, .07, near), gk).sub(U.wet.mul(.2)).clamp(.04, 1)); metal.assign(0);
      cvP.assign(cov.mul(glassK)); emi.assign(mix(glow, U.horizon.mul(.36).mul(core.oneMinus()), open).mul(cov).mul(glassK).mul(mix(1, frame.oneMinus(), near.mul(open.oneMinus()))));
      const wob = vec3(h1(cell.add(3.1)).sub(.5), h1(cell.add(9.4)).sub(.5), 0).mul(.012), bump = mn.xy.mul(select(ash, 0, 1)).mul(near).mul(cov.oneMinus()).mul(.7);
      If(gridded.and(grid.equal(3)), () => { // 33 Thomas Street: granite shafts, dark recesses between them, two rows of great air vents
        const slot = pulse(bx, float(.94), float(1.06), wx).add(pulse(bx, float(-.06), float(.06), wx)).min(1), row = max(smoothstep(11.2, 10.8, top).mul(smoothstep(1.8, 2.2, top)), smoothstep(40.8, 41.2, y).mul(smoothstep(50.2, 49.8, y))), vent = row.mul(pulse(bx, float(.18), float(.82), wx)).mul(select(W.greaterThan(5), 1, 0)), seams = pulse(P.y.div(3.7), float(0), float(.02), clamp(fwidth(P.y.div(3.7)), 1e-4, 1));
        col.assign(mix(mix(col, col.mul(.34), max(slot, seams.mul(.35))), vec3(.022, .023, .026), vent)); });
      nor.assign(normalize(N.add(T.mul(mix(bump.x, wob.x, gk))).add(vec3(0, 1, 0).mul(mix(bump.y, wob.y, gk)))));
      // curtain walls reflect; F is the coating's reflectance, stronger at a glancing angle
      If(glassy.and(isBlind.not()).and(C.y.sub(100).lessThan(.5).or(C.y.sub(100).greaterThan(2.5))).and(back.not()), () => { const Rn = normalize(nor), R = V.negate().add(Rn.mul(dot(V, Rn).mul(2))), F0 = mix(.12, .24, hash(seed.mul(71.9))).mul(select(trump, .62, 1)), F = F0.add(float(1).sub(F0).mul(float(1).sub(max(dot(V, Rn), 0)).pow(5))); const g0 = mix(vec3(1), tintA.div(max(max(tintA.r, tintA.g), tintA.b)), .6);
        const body = mix(select(solidK, .02, float(.16).mul(louv.oneMinus())), mix(float(1), oneM(frame), near), cov.mul(glassK)).mul(mix(.42, 1.42, spots)).mul(topGap).mul(select(low, .6, 1)); emi.addAssign(mirrored(P, N, normalize(R), max(fwidth(u), fwidth(y))).mul(g0).mul(F).mul(body)); });
      // shop fascia: a coloured sign band above each storefront
      const sb0 = float(.80), sb1 = float(.95), shop = floor(bx.div(3)), sh0 = h1(vec2(shop.add(seed.mul(661)), 7)), sh1 = h1(vec2(shop.add(seed.mul(661)), 19)), gyl = y.div(h1f), px_ = dFdx(vec2(u, y)), py_ = dFdy(vec2(u, y));
      If(store.and(isBlind.not()).and(gyl.greaterThan(sb0)).and(gyl.lessThan(sb1)).and(sh0.greaterThan(.25)), () => {
        const sc_ = mix(mix(vec3(.02, .022, .026), vec3(.27, .02, .02), step(.6, sh1)), mix(vec3(.02, .06, .17), vec3(.02, .10, .05), step(.7, sh1)), step(.66, sh0)), bh = h1f.mul(.15), sw = bh.mul(8), wd = bw.mul(3), cx = fract(bx.div(3)).sub(.5).mul(wd), ci = floor(h1(vec2(shop, seed.mul(43))).mul(64)), sc1 = vec2(float(1).div(sw.mul(4)), float(-1).div(bh.mul(16))), q = vec2(cx.div(sw).add(.5), gyl.sub(sb0).div(sb1.sub(sb0)).oneMinus());
        const L = texture(shops, vec2(ci.mod(4).add(clamp(q.x, .004, .996)).div(4), floor(ci.div(4)).add(q.y).div(16))).grad(px_.mul(sc1), py_.mul(sc1)).r;
        col.assign(mix(sc_, vec3(.75, .72, .66), L)); rough.assign(.45); nor.assign(N); emi.assign(mix(sc_.mul(.35), vec3(1, .86, .66).mul(1.3), L).mul(U.night)); });
      emi.addAssign(col.mul(metal.oneMinus()).mul(U.night).mul(vec3(1, .64, .36).mul(lampLight(N.xz.mul(4)).mul(exp(max(y.sub(4), 0).div(-6))).mul(.42)).add(vec3(1, .75, .55).mul(exp(max(y, 0).div(-60)).mul(.022))))); emi.addAssign(col.mul(metal.oneMinus()).add(.012).mul(screenLight(N))); // street-lamp spill + bounce, light of the Times Square screens
      If(back, () => { col.assign(base.mul(md).mul(.8)); rough.assign(.9); emi.assign(vec3(0)); nor.assign(N.negate()); });
    });
    If(gridded, () => { const yy = P.y.sub(ground), slope = N.y.greaterThan(.12).and(N.y.lessThan(.96));
      If(wfc.and(slope).and(yy.greaterThan(H.mul(.80))), () => { col.assign(vec3(.185, .265, .225).mul(mx_noise_float(P.mul(vec3(.35, .12, .35))).mul(.22).add(1))); rough.assign(.72); metal.assign(0); emi.assign(vec3(0)); }); // weathered copper tops
      If(grid.equal(4).and(slope).and(yy.greaterThan(H.mul(.80))), () => { col.assign(vec3(.045, .05, .056)); rough.assign(.42); emi.assign(vec3(0)); }); /* 60 Wall's dark hipped roof */ });
    // landmark finishes (pipeline/build_looks.py)
    const look = C.y.sub(100), ly = P.y.sub(ground), LT = normalize(vec3(N.z.negate(), .0001, N.x)), wallK = clamp(float(1).sub(abs(N.y)).mul(4), 0, 1);
    If(look.greaterThan(.5).and(look.lessThan(39)), () => { const No = select(back, N.negate(), N); // some surveyed towers are stored inside out
      If(look.lessThan(2.5), () => { // mirror glass: storey lines and panel joints only, the sky does the rest
        const one = look.lessThan(1.5), fl = fract(ly.div(4.05)), fw = clamp(fwidth(ly.div(4.05)), 1e-4, 1), line = pulse(ly.div(4.05), float(0), float(.10), fw), jw = clamp(fwidth(u.div(1.52)), 1e-4, 1), joint = pulse(u.div(1.52), float(0), float(.05), jw), pane = h1(vec2(floor(u.div(1.52)), floor(ly.div(4.05)))), near = smoothstep(.5, .1, max(fw, jw));
        const g = select(one, vec3(.30, .47, .72), vec3(.50, .63, .76)).mul(mix(1, pane.mul(.16).add(.92), near)), k = clamp(line.mul(.45).add(joint.mul(.3)), 0, .6);
        const mast = one.and(ly.greaterThan(416)); col.assign(select(mast, vec3(.30, .31, .33), mix(g, g.mul(.45), k))); metal.assign(select(mast, .5, .92)); rough.assign(select(mast, .45, mix(.10, .3, k))); nor.assign(normalize(No.add(LT.mul(pane.sub(.5).mul(.010).mul(near)))));
        const Rm = normalize(nor), Rr = V.negate().add(Rm.mul(dot(V, Rm).mul(2))), Fm = mix(col.mul(1.25), vec3(1), float(1).sub(max(dot(V, Rm), 0)).pow(5)), refl = mirrored(P, No, normalize(Rr), max(fwidth(u), fwidth(ly))).mul(Fm).mul(wallK).mul(select(mast, 0, .70)).mul(line.mul(.45).oneMinus()).toVar(); col.assign(mix(col, col.mul(.22), select(mast, 0, wallK))); metal.assign(mix(metal, 0, select(mast, 0, wallK)));
        const pc = vec2(floor(u.div(3.04)), floor(ly.div(4.05))), pw = max(clamp(fwidth(u.div(3.04)), 1e-4, 9), fw), fl2 = h1(vec2(pc.y, seed.mul(331))), on = step(mix(h1(pc.add(seed.mul(77))), fl2, .5), .36).mul(mix(.2, 1, fl2.mul(h1(pc.add(9)))));
        emi.assign(mix(vec3(1, .84, .62), vec3(.80, .91, 1), fl2).mul(mix(on.mul(.62), sparkle(pc.x, pc.y, pw, seed).mul(.11), smoothstep(.5, 1.3, pw))).mul(line.add(joint).min(1).mul(near).oneMinus()).mul(U.night).mul(wallK)); If(mast, () => { emi.assign(vec3(.75, .86, 1).mul(U.night).mul(.30)); }); emi.addAssign(refl);
      });
      If(look.greaterThan(2.5).and(look.lessThan(3.5)).and(wallK.greaterThan(.5)), () => { // folds of steel that drift sideways from floor to floor
        const w = sin(u.mul(.62).add(sin(ly.mul(.045)).mul(1.9)).add(mx_noise_float(vec2(u.mul(.09), ly.mul(.022))).mul(5))), wu = u.div(2.1), wv = ly.div(3.42), glassy2 = pulse(wu, float(.27), float(.73), clamp(fwidth(wu), 1e-4, 4)).mul(pulse(wv, float(.24), float(.84), clamp(fwidth(wv), 1e-4, 4))).mul(step(.001, cvP.add(step(30, ly))));
        col.assign(mix(vec3(.60, .61, .62), vec3(.05, .06, .07), glassy2.mul(.85))); metal.assign(mix(.70, 0, glassy2)); rough.assign(mix(.42, .12, glassy2)); nor.assign(normalize(No.add(LT.mul(w.mul(mix(.42, .1, glassy2))))));
      });
      If(look.greaterThan(3.5).and(look.lessThan(4.5)), () => { const lum = dot(col, vec3(.3, .6, .1)); col.assign(mix(col, vec3(.66, .61, .505).mul(lum.mul(.5).add(.72)), smoothstep(.10, .22, lum))); });
      If(look.equal(6).or(look.equal(7)), () => { const lum = dot(col, vec3(.3, .6, .1)); col.assign(mix(col, vec3(.60, .565, .49).mul(lum.mul(.6).add(.66)), smoothstep(.12, .24, lum))); }); // plain limestone
      If(look.equal(7).and(N.y.greaterThan(.15)).and(ly.greaterThan(24)), () => { const seam = smoothstep(.42, .5, abs(fract(P.x.mul(CA_).add(P.z.mul(SA_)).div(.75)).sub(.5))).mul(smoothstep(.6, .1, dist.div(400))); col.assign(vec3(.17, .30, .245).mul(mx_noise_float(P.mul(vec3(.12, .3, .12))).mul(.22).add(1)).mul(seam.mul(.25).oneMinus())); rough.assign(.75); }); // Grand Central's green copper roofs
      const five = look.greaterThan(4.5).and(look.lessThan(5.5)), four = look.greaterThan(3.5).and(look.lessThan(4.5)); const cu = select(five, smoothstep(221, 223, ly), select(four, smoothstep(207, 209, ly).mul(select(N.y.greaterThan(.15), 1, .55)), 0));
      col.assign(mix(col, vec3(.20, .43, .35).mul(mx_noise_float(P.mul(vec3(.5, .15, .5))).mul(.18).add(1)), cu)); rough.assign(mix(rough, .7, cu)); emi.assign(emi.mul(cu.oneMinus()).add(col.mul(U.night).mul(select(five, smoothstep(190, 235, ly).mul(1.1), select(four, smoothstep(110, 215, ly).mul(.95), 0))).mul(vec3(1, .88, .68)))); // floodlit crowns
    });
    col.assign(mix(col, vec3(1, .50, .10), chosen.mul(.6))); emi.addAssign(vec3(1, .46, .10).mul(chosen).mul(mix(float(.16), .05, U.night)));
    return vec4(col, 1);
  });
  m.colorNode = surf(); m.roughnessNode = rough; m.metalnessNode = metal; m.emissiveNode = emi; m.normalNode = normalize(cameraViewMatrix.mul(vec4(nor, 0)).xyz);
  m.aoNode = aoP; m.outputNode = vec4(min(output.rgb, vec3(9)), 1);
  m.positionNode = shownPosition(); return m;
}
const oneM = x => float(1).sub(x);
