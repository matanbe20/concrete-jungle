import * as THREE from 'three/webgpu';
import { Fn, If, attribute, texture, int, vec2, vec3, vec4, float, floor, fract, mix, step, smoothstep, clamp, max, min, abs, dot, normalize, positionWorld, cameraPosition, cameraViewMatrix, fwidth, varying, property, mx_noise_float, mx_worley_noise_float, exp, dFdx, dFdy, cross, positionView, select, sin } from 'three/tsl';
import { U } from './env.js'; import { skyVis, lampLight } from './sky_occ.js';
// classes: road sidewalk plaza grass path court white yellow curb deck pier pool track lake bulkhead dirt bed sand rock granite timber esplanade cycle deckedge riprap under
// light thrown by the Times Square screens onto the street
import { screenLight } from './screenlight.js';
// rings where drops land in puddles
const ripple = (p, d) => { const one = (s, o) => { const q = p.mul(s).add(o), i = floor(q), h = fract(sin(dot(i, vec2(127.1, 311.7))).mul(43758.5)), f = fract(q).sub(.5).sub(vec2(h, fract(h.mul(57.3))).sub(.5).mul(.4)), a = fract(U.time.mul(1.6).add(h.mul(9))), r = f.length(), x = r.sub(a.mul(.34)); return f.div(max(r, .02)).mul(sin(x.mul(70))).mul(exp(abs(x).mul(-26))).mul(a.oneMinus()); }; const g = one(2.6, 0).add(one(4.1, 7.3)).mul(.10).mul(U.rain).mul(smoothstep(26, 8, d)); return vec3(g.x, 0, g.y); };
export function groundMaterial(tex) {
  const m = new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide }), spec = property('float', 'gS');
  const cls = varying(attribute('p4', 'vec4').w.mul(32767), 'gc'), col = property('vec3', 'gCol'), rough = property('float', 'gR'), nor = property('vec3', 'gN');
  const T = (map, uv, l) => texture(tex[map], uv).depth(int(l));
  const surf = Fn(() => {
    const P = positionWorld, c = cls.round(), n0 = normalize(cross(dFdx(P), dFdy(P))).toVar(); n0.assign(select(dot(n0, cameraPosition.sub(P)).lessThan(0), n0.negate(), n0));
    const n1 = mx_noise_float(P.xz.mul(.09)), n2 = mx_noise_float(P.xz.mul(.9)), n3 = mx_noise_float(P.xz.mul(.021)), bx = vec3(0).toVar(), k = float(0).toVar();
    const lay = (l, s) => { const uv = P.xz.div(s); bx.assign(T('groundnor', uv, l).xyz.mul(2).sub(1)); return T('grounddiff', uv, l).rgb.mul(2); };
    rough.assign(.9); col.assign(vec3(.3)); k.assign(.6); spec.assign(1);
    If(c.lessThan(.5), () => { // asphalt with patches and tar seams
      const t = lay(0, 3.1), patch = step(.62, mx_noise_float(floor(P.xz.div(vec2(4.3, 7.1))).mul(3.7)).add(.35)); col.assign(vec3(.082, .082, .085).mul(t).mul(n1.mul(.22).add(1)).mul(mix(1, .74, patch)).mul(n3.mul(.2).add(1))); rough.assign(.86);
    }).ElseIf(c.lessThan(1.5), () => { // 5 ft concrete flags
      const t = lay(2, 2.6), g = abs(fract(P.xz.div(1.524)).sub(.5)), w = fwidth(P.xz.div(1.524)), j = max(smoothstep(vec2(.5).sub(w).sub(.006), vec2(.5).sub(.004), g).x, smoothstep(vec2(.5).sub(w).sub(.006), vec2(.5).sub(.004), g).y), f = fract(sin(dot(floor(P.xz.div(1.524).add(.5)), vec2(12.9, 78.2))).mul(43758.5));
      col.assign(vec3(.33, .32, .30).mul(t).mul(mix(.86, 1.1, f)).mul(n1.mul(.14).add(1)).mul(j.mul(.45).oneMinus()));
    }).ElseIf(c.lessThan(2.5), () => { col.assign(vec3(.27, .26, .245).mul(lay(4, 3.4)).mul(n1.mul(.2).add(1))); })
      .ElseIf(c.lessThan(3.5), () => { const t = lay(6, 2.8), g = mix(vec3(.050, .100, .024), vec3(.092, .134, .038), n1.mul(.5).add(.5)); col.assign(mix(g, vec3(.17, .135, .075), U.leaf.oneMinus().mul(.55)).mul(t.g.mul(.6).add(.4)).mul(n2.mul(.22).add(1)).mul(n3.mul(.22).add(1))); const worn = smoothstep(.34, .62, mx_noise_float(P.xz.mul(.33)).add(n3.mul(.5))); col.assign(mix(col, vec3(.15, .115, .07).mul(t.g), worn.mul(.55))); rough.assign(.95); })
      .ElseIf(c.lessThan(4.5), () => { col.assign(vec3(.165, .16, .152).mul(lay(0, 2.4))); })
      .ElseIf(c.lessThan(5.5), () => { col.assign(mix(vec3(.105, .15, .125), vec3(.13, .135, .14), smoothstep(-.3, .3, n3)).mul(lay(4, 3))); })
      .ElseIf(c.lessThan(6.5), () => { const w = smoothstep(-.75, .1, n2.add(mx_noise_float(P.xz.mul(5)).mul(.5))); col.assign(mix(vec3(.16), vec3(.66, .66, .64), w)); rough.assign(.6); k.assign(.2); })
      .ElseIf(c.lessThan(7.5), () => { col.assign(vec3(.62, .40, .06).mul(n2.mul(.2).add(1))); rough.assign(.6); k.assign(.2); })
      .ElseIf(c.lessThan(8.5), () => { col.assign(vec3(.30, .295, .28).mul(lay(2, 2.6))); })
      .ElseIf(c.lessThan(9.5), () => { col.assign(vec3(.30, .29, .27).mul(n1.mul(.2).add(1))); })
      .ElseIf(c.lessThan(10.5), () => { col.assign(vec3(.24, .21, .17).mul(lay(4, 3))); })
      .ElseIf(c.lessThan(11.5), () => { col.assign(vec3(.05, .28, .36)); rough.assign(.08); k.assign(0); })
      .ElseIf(c.lessThan(12.5), () => { col.assign(vec3(.34, .10, .07)); })
      .ElseIf(c.lessThan(13.5), () => { const el = cameraPosition.sub(P).normalize().y; col.assign(mix(vec3(.018, .032, .026), vec3(.030, .050, .024), smoothstep(.45, .04, el).mul(n2.mul(.35).add(.75)))); spec.assign(mix(.11, .80, smoothstep(.06, .5, el))); rough.assign(.10); k.assign(0); const w = vec2(mx_noise_float(P.xz.mul(1.3).add(U.time.mul(.6))), mx_noise_float(P.xz.mul(1.7).sub(U.time.mul(.5)))); bx.assign(vec3(w.mul(.05), 1)); k.assign(1); })
      .ElseIf(c.greaterThan(24.5), () => { col.assign(vec3(.012, .012, .011)); rough.assign(1); k.assign(0); }) // below the piers
      .ElseIf(c.greaterThan(23.5), () => { // embankment of loose stone: every facet its own grey, green and wet near the water
        const h = fract(sin(dot(floor(n0.mul(7)), vec3(127.1, 311.7, 74.7))).mul(43758.5)), wet = smoothstep(1.35, .4, P.y.add(n2.mul(.4))), st = mx_worley_noise_float(P.mul(1.15).add(n0.mul(.4))), gap = smoothstep(.78, .36, st).mul(.82).add(.18); col.assign(mix(vec3(.105, .098, .088), vec3(.235, .222, .20), h).mul(gap).mul(lay(4, 1.7)).mul(n2.mul(.3).add(1))); col.assign(mix(col, vec3(.030, .036, .018), wet.mul(.85))); rough.assign(mix(.9, .45, wet)); k.assign(1); })
      .ElseIf(c.greaterThan(22.5), () => { // concrete edge of a deck, stained below, timber fenders in front of it
        const a = P.x.mul(n0.z).sub(P.z.mul(n0.x)), f = abs(fract(a.div(2.4)).sub(.5)), post = step(f, .075), run = mx_noise_float(vec2(a.mul(1.9), P.y.mul(.35))); col.assign(vec3(.30, .285, .26).mul(run.mul(.28).add(.92)).mul(lay(2, 2.2))); col.assign(mix(col, vec3(.085, .062, .044).mul(n2.mul(.4).add(1)), post)); })
      .ElseIf(c.greaterThan(21.5), () => { col.assign(vec3(.105, .105, .108).mul(lay(0, 2.1)).mul(n1.mul(.12).add(1))); rough.assign(.88); }) // Greenway bike path
      .ElseIf(c.greaterThan(20.5), () => { // esplanade: rows of grey concrete and stone pavers along the shore
        const q = vec2(P.x.mul(.985).add(P.z.mul(.174)), P.z.mul(.985).sub(P.x.mul(.174))).div(vec2(.61, .915)), a = vec2(q.x, q.y.add(floor(q.x).mul(.5))), id = floor(a), h = fract(sin(dot(id, vec2(127.1, 311.7))).mul(43758.5)), w = fwidth(q).max(1e-4), nr = smoothstep(.6, .12, max(w.x, w.y)), g = abs(fract(a).sub(.5)), j = max(smoothstep(vec2(.5).sub(w).sub(.012), vec2(.5).sub(.004), g).x, smoothstep(vec2(.5).sub(w).sub(.012), vec2(.5).sub(.004), g).y);
        col.assign(vec3(.285, .275, .255).mul(lay(4, 2.6)).mul(mix(1, h.mul(.30).add(.85), nr)).mul(n1.mul(.14).add(1)).mul(n3.mul(.12).add(1)).mul(j.mul(nr).mul(.5).oneMinus())); rough.assign(.82); k.assign(.35); })
      .ElseIf(c.greaterThan(19.5), () => { const a = P.x.mul(.985).add(P.z.mul(.174)).div(.145), id = floor(a), h = fract(sin(id.mul(12.9898)).mul(43758.5)), w = fwidth(a), nr = smoothstep(.6, .15, w), j = smoothstep(float(.5).sub(w).sub(.05), .5, abs(fract(a).sub(.5))); col.assign(mix(vec3(.17, .13, .095), vec3(.235, .21, .18), n1.mul(.5).add(.5)).mul(mix(1, h.mul(.4).add(.8), nr)).mul(j.mul(nr).mul(.75).oneMinus())); rough.assign(.85); k.assign(0); }) // boards of the floating docks
      .ElseIf(c.greaterThan(18.5), () => { // granite of the World Trade Center site: long narrow stones, laid along the streets there
        const q = vec2(P.x.mul(.874).add(P.z.mul(.486)), P.z.mul(.874).sub(P.x.mul(.486))), v = q.y.div(.46), row = floor(v), h0 = fract(sin(row.mul(12.9898)).mul(43758.5)), a = q.x.div(1.52).add(h0), id = vec2(floor(a), row), h = fract(sin(dot(id, vec2(127.1, 311.7))).mul(43758.5)), w = fwidth(vec2(a, v)).max(1e-4), nr = smoothstep(.6, .15, max(w.x, w.y)), g = abs(fract(vec2(a, v)).sub(.5)), j = max(smoothstep(vec2(.5).sub(w).sub(vec2(.004, .012)), vec2(.5).sub(vec2(.001, .004)), g).x, smoothstep(vec2(.5).sub(w).sub(vec2(.004, .012)), vec2(.5).sub(vec2(.001, .004)), g).y);
        col.assign(vec3(.235, .235, .23).mul(lay(4, 2.2)).mul(mix(1, h.mul(.34).add(.83), nr)).mul(n1.mul(.10).add(1)).mul(j.mul(nr).mul(.5).oneMinus())); rough.assign(.72); k.assign(.35); })
      .ElseIf(c.greaterThan(17.5), () => { const t = lay(4, 2.7), w = P.x.mul(.52).sub(P.z.mul(.85)), band = mx_noise_float(vec3(w.mul(.9), P.y.mul(1.4), w.mul(.2).add(P.x.mul(.15)))); col.assign(mix(vec3(.060, .057, .053), vec3(.150, .143, .131), band.mul(.5).add(.5).add(n2.mul(.25)).clamp(0, 1)).mul(t).mul(n1.mul(.2).add(1))); const wp = n2.mul(.05).add(mx_noise_float(P.mul(.22)).mul(.12)), j1 = w.mul(.40).add(P.y.mul(.10)).add(wp), j2 = P.x.mul(.17).add(P.z.mul(.10)).sub(P.y.mul(.04)).add(wp.mul(.7)), jl = (v, r) => { const id = floor(v), f = fract(v), hh = fract(sin(id.mul(78.23).add(r)).mul(43758.5)), wd = fwidth(v).max(1e-4); return smoothstep(float(.045).mul(hh.add(.35)).add(wd), 0, min(f, f.oneMinus())).mul(hh.mul(.7).add(.3)).mul(smoothstep(.6, .15, wd)); }, ck = max(jl(j1, 0), jl(j2, 3.7).mul(.8)).mul(.50).oneMinus().mul(jl(j1.mul(4.3), 9.1).mul(.22).oneMinus()), slabT = fract(sin(dot(vec2(floor(j1), floor(j2)), vec2(127.1, 311.7))).mul(43758.5)).mul(.30).add(.84); col.mulAssign(ck.mul(slabT)); col.assign(mix(col, vec3(.10, .12, .045), smoothstep(.25, .6, n1.add(n2.mul(.3))).mul(.55))); rough.assign(.82); k.assign(1); })
      .ElseIf(c.greaterThan(16.5), () => { col.assign(vec3(.46, .38, .27).mul(lay(4, 2)).mul(n2.mul(.12).add(1))); rough.assign(1); })
      .ElseIf(c.greaterThan(15.5), () => { const t = lay(6, 1.3); col.assign(vec3(.075, .05, .034).mul(t).mul(n2.mul(.3).add(1))); rough.assign(1); k.assign(1); })
      .ElseIf(c.greaterThan(14.5), () => { col.assign(vec3(.30, .20, .125).mul(lay(4, 2.6)).mul(n1.mul(.15).add(1))); rough.assign(.95); })
      .Else(() => { // quay wall: granite courses under a pale coping, dark and green where the tide reaches
        const a = P.x.mul(n0.z).sub(P.z.mul(n0.x)), v = P.y.div(.62), row = floor(v), u = a.div(1.35).add(row.mul(.5)), h = fract(sin(dot(vec2(floor(u), row), vec2(127.1, 311.7))).mul(43758.5)), w = fwidth(vec2(u, v)).max(1e-4), nr = smoothstep(.6, .15, max(w.x, w.y)), g = abs(fract(vec2(u, v)).sub(.5)), j = max(smoothstep(vec2(.5).sub(w).sub(vec2(.012, .03)), vec2(.5), g).x, smoothstep(vec2(.5).sub(w).sub(vec2(.012, .03)), vec2(.5), g).y), wet = smoothstep(1.05, .35, P.y.add(n2.mul(.25)));
        col.assign(vec3(.235, .222, .20).mul(mix(1, h.mul(.45).add(.78), nr)).mul(mx_noise_float(vec2(a.mul(1.3), P.y.mul(.3))).mul(.22).add(1)).mul(j.mul(nr).mul(.55).oneMinus())); col.assign(mix(col, vec3(.028, .034, .016), wet.mul(.88))); rough.assign(mix(.88, .4, wet)); });
    const flat = smoothstep(.5, .9, n0.y), pud = smoothstep(.05, .35, n1.add(n2.mul(.25))).mul(U.wet).mul(flat);
    col.mulAssign(mix(1, .5, U.wet.mul(flat))); rough.assign(mix(mix(rough, .42, U.wet.mul(flat).mul(.8)), .05, pud.mul(pud)));
    const d = cameraPosition.sub(P).length(); nor.assign(normalize(n0.add(vec3(bx.x, 0, bx.y.negate()).mul(k).mul(smoothstep(140, 20, d)).mul(pud.oneMinus())).add(ripple(P.xz, d).mul(pud))));
    return vec4(col, 1);
  });
  m.colorNode = surf(); m.roughnessNode = rough; m.specularIntensityNode = spec; m.metalness = 0; m.normalNode = normalize(cameraViewMatrix.mul(vec4(nor, 0)).xyz); m.aoNode = skyVis(float(0), 1); m.emissiveNode = col.mul(U.night).mul(vec3(1, .64, .36).mul(lampLight(vec2(0))).mul(.95).add(vec3(1, .8, .65).mul(.010))).add(col.mul(screenLight(vec3(0, 1, 0)))); return m;
}
// harbour and rivers: sum of moving noise gradients, physically plausible Fresnel from the standard material
export function waterMesh(coast, skyline) {
  const m = new THREE.MeshPhysicalNodeMaterial(); const g = new THREE.CircleGeometry(60000, 96).rotateX(-Math.PI / 2);
  const s = Fn(([p, t]) => { const e = .15, f = q => mx_noise_float(q.mul(.045).add(t.mul(.05))).mul(.8).add(mx_noise_float(q.mul(vec2(.13, .21)).sub(t.mul(.13))).mul(.42)).add(mx_noise_float(q.mul(vec2(.5, .8)).add(t.mul(.35))).mul(.17)).add(mx_noise_float(q.mul(vec2(1.5, 2.3)).sub(t.mul(.7))).mul(.055)), h = f(p); return vec2(f(p.add(vec2(e, 0))).sub(h), f(p.add(vec2(0, e))).sub(h)).div(e); });
  const P = positionWorld, d = cameraPosition.sub(P).length(), fade = float(1).div(d.mul(.0011).add(1));
  const grad = s(P.xz, U.time).mul(fade).mul(.55); m.normalNode = normalize(cameraViewMatrix.mul(vec4(grad.x.negate(), 1, grad.y.negate(), 0)).xyz);
  // beyond the mapped region the plane carries the real coarse coastline, so the far horizon is land where there is land
  const o = max(max(P.x.add(6030).negate(), P.x.sub(7390)), max(P.z.add(15430).negate(), P.z.sub(8190))), ld = smoothstep(.35, .65, texture(coast, P.xz.add(64000).div(128000)).r).mul(smoothstep(0, 60, o));
  const sea = mix(vec3(.018, .022, .017), vec3(.027, .030, .021), mx_noise_float(P.xz.mul(.0021)).mul(.5).add(.5)), soil = mix(vec3(.10, .115, .07), vec3(.20, .19, .17), mx_noise_float(P.xz.mul(.0016)).mul(.5).add(mx_noise_float(P.xz.mul(.009)).mul(.35)).add(.5).clamp(0, 1));
  m.normalNode = normalize(cameraViewMatrix.mul(vec4(grad.x.negate().mul(ld.oneMinus()), 1, grad.y.negate().mul(ld.oneMinus()), 0)).xyz); m.colorNode = mix(sea, soil, ld); m.roughnessNode = mix(mix(float(.42), float(.16), fade), 1, ld); m.specularIntensityNode = mix(float(.36), 0, ld); m.metalness = 0;
  // the lit skyline mirrored in the rivers: follow the reflected ray over a height map of the city until it passes below a rooftop
  m.emissiveNode = Fn(() => {
    const V = P.sub(cameraPosition).normalize(), n = normalize(vec3(grad.x.negate().mul(.55), 1, grad.y.negate().mul(.55))), r0 = V.sub(n.mul(dot(V, n).mul(2))), r = vec3(r0.x, max(r0.y, .004), r0.z), e = r.xz.normalize(), up = r.y.div(max(r.xz.length(), .05)), acc = float(0).toVar(), hue = float(0).toVar(), j = fract(sin(dot(P.xz, vec2(12.9898, 78.233))).mul(43758.5453)).mul(.25);
    for (let i = 0; i < 12; i++) { const t = float(45 * Math.pow(1.42, i)).mul(j.add(1)), q = P.xz.add(e.mul(t)), s = texture(skyline, q.sub(vec2(-6144, -15360)).div(vec2(13312, 23040))).level(0).r, h = s.mul(s).mul(510), y = up.mul(t), hit = smoothstep(y, y.add(8), h).mul(acc.oneMinus()), c = floor(q.div(48)), k = fract(sin(dot(c, vec2(41.3, 17.9))).mul(4375.5)); acc.addAssign(hit); hue.addAssign(hit.mul(k.mul(k).mul(1.5).add(.18)).mul(exp(t.mul(-.00022)))); }
    const F = float(1).sub(max(dot(V.negate(), n), 0)).pow(5).mul(.90).add(.03); return vec3(1, .70, .42).mul(hue).mul(F).mul(.42).mul(U.night).mul(ld.oneMinus());
  })();
  const w = new THREE.Mesh(g, m); w.position.y = -.9; w.receiveShadow = false; w.frustumCulled = false; w.name = 'water'; return w;
}
