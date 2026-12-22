import { BASE } from './env.js'; import * as THREE from 'three/webgpu';
import { pass, mrt, output, normalView, velocity, vec3, vec4, float, uniform, screenUV, mix, exp, max, clamp, dot, normalize, positionWorld, cameraPosition, builtinAOContext, renderOutput, fog, Fn, pow, smoothstep, sample, packNormalToRGB, unpackRGBToNormal } from 'three/tsl';
import { CSMShadowNode } from 'three/addons/csm/CSMShadowNode.js'; import { SkyMesh } from 'three/addons/objects/SkyMesh.js';
import { ao } from 'three/addons/tsl/display/GTAONode.js'; import { traa } from 'three/addons/tsl/display/TRAANode.js'; import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { U } from './env.js'; import { loadArrays } from './textures.js'; import { facadeMaterial, buildingTable } from './facade.js'; import { groundMaterial, waterMesh } from './ground.js'; import { Tiles } from './tiles.js'; import { loadSVF } from './sky_occ.js'; import { Props } from './props.js'; import { Traffic } from './traffic.js'; import { Far } from './far.js'; import { Bridges } from './bridges.js'; import { Controls } from './controls.js'; import { Pools } from './pools.js'; import { People } from './people.js'; import { sunDirection, nyDate } from './sun.js';
const Q = new URLSearchParams(location.search), $ = s => document.querySelector(s), bar = (p, m) => { $('#bar i').style.width = p * 100 + '%'; if (m) $('#msg').textContent = m; };
export const VIEWS = { // [x,y,z, yaw deg (0 = north, clockwise), pitch deg, fov]
  topofrock: { lat: 40.75895, lon: -73.97935, y: 275, yaw: 209, pitch: -8, fov: 55, h: 17.2 }, fifth: { lat: 40.75000, lon: -73.98341, g: 1.7, yaw: 217, pitch: 24, fov: 74, h: 10.5 }, fifth47: { lat: 40.75690, lon: -73.97835, g: 1.7, yaw: 209, pitch: 5, fov: 62, h: 10.5 },
  times: { lat: 40.75895, lon: -73.98490, g: 2, yaw: 196, pitch: 10, fov: 66, h: 21.6 }, park: { lat: 40.7768, lon: -73.9690, y: 330, yaw: 209, pitch: -20, fov: 58, h: 16.5 }, dumbo: { lat: 40.70530, lon: -73.99020, y: 7, yaw: 262, pitch: 8, fov: 68, h: 9.5 }, street46: { lat: 40.7577, lon: -73.9850, y: 130, yaw: 100, pitch: -28, fov: 60, h: 15 } };
const err = window.__err = []; addEventListener('error', e => err.push(e.message)); addEventListener('unhandledrejection', e => err.push(String(e.reason?.stack || e.reason)));
export const app = window.app = { VIEWS, ready: false };
async function boot() {
  const renderer = new THREE.WebGPURenderer({ canvas: $('#c'), antialias: false, reversedDepthBuffer: true, powerPreference: 'high-performance', forceWebGL: Q.has('webgl'), trackTimestamp: Q.has('perf') });
  await renderer.init(); app.backend = renderer.backend.isWebGPUBackend ? 'WebGPU' : 'WebGL2'; renderer.setPixelRatio(+(Q.get('pr') || Math.min(devicePixelRatio, 1.5))); renderer.setSize(innerWidth, innerHeight); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; renderer.toneMapping = THREE.AgXToneMapping;
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, .3, 60000); cam.rotation.order = 'YXZ'; bar(.08, 'Loading materials'); let n = 0;
  const [tex, tb] = await Promise.all([loadArrays(renderer, () => bar(.08 + .4 * ++n / 48)), fetch(BASE + 'tiles/buildings.bin').then(r => r.arrayBuffer()), loadSVF()]);
  const mats = { facade: facadeMaterial(tex, buildingTable(new Float32Array(tb))), ground: groundMaterial(tex) };
  const hzD = dir => { const s = max(dot(dir, U.sun), 0); return U.horizon.add(U.glow.mul(pow(s, 8).mul(.22).add(pow(s, 64).mul(.30)))); }, hz = Fn(() => hzD(normalize(positionWorld.sub(cameraPosition))));
  // sky, sun, haze. The sky is white-balanced (cameras are) and gets the city's skyglow at night
  const grade = (k, vis) => { const c = k.material.colorNode, dir = normalize(positionWorld.sub(vis ? cameraPosition : vec3(0))), up = max(dir.y, 0); k.material.colorNode = Fn(() => { const s = vec4(c).rgb.toVar(), l = dot(s, vec3(.2126, .7152, .0722)); s.assign(mix(vec3(l), s, vis ? .92 : .52).mul(vis ? vec3(1) : vec3(1.05, 1, .93))); if (vis) s.assign(mix(s, hzD(dir), exp(up.mul(-10)))); return vec4(s.add(mix(vec3(.030, .026, .030), vec3(.007, .009, .017), pow(up, .45)).mul(U.night)), 1); })(); };
  const sky = new SkyMesh(); sky.scale.setScalar(50000); sky.material.depthWrite = false; scene.add(sky); sky.cloudCoverage.value = .32; sky.cloudDensity.value = .35; sky.cloudElevation.value = .45; sky.material.fog = false; grade(sky, 1);
  const sun = new THREE.DirectionalLight(0xffffff, 3); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.camera.near = 1; sun.shadow.camera.far = 6000; sun.shadow.bias = -.0004; sun.shadow.normalBias = .4; scene.add(sun, sun.target);
  const csm = new CSMShadowNode(sun, { cascades: 4, maxFar: 2600, mode: 'custom', lightMargin: 1200, customSplitsCallback: (c, near, far, b) => { b.push(.018, .075, .28, 1); } }); csm.fade = true; sun.shadow.shadowNode = csm;
  const hemi = new THREE.HemisphereLight(0xffffff, 0x555048, .4); scene.add(hemi); const coast = await new THREE.TextureLoader().loadAsync(BASE + 'tiles/coast.png'); coast.flipY = false; scene.add(waterMesh(coast));
  const fogF = Fn(() => { const L = positionWorld.sub(cameraPosition).length(), m = max(cameraPosition.y.add(positionWorld.y).mul(.5), 0); return max(float(1).sub(exp(L.mul(U.haze).mul(exp(m.div(U.hazeH).negate())).negate())), smoothstep(6000, 42000, L)); });
  scene.fogNode = fog(hz(), fogF());
  const pm = new THREE.PMREMGenerator(renderer), eS = new THREE.Scene(), eSky = new SkyMesh(); eSky.scale.setScalar(500); eSky.showSunDisc.value = 0; eS.add(eSky); grade(eSky, 0); const gnd = new THREE.Mesh(new THREE.SphereGeometry(300, 24, 12, 0, 6.2832, Math.PI / 2 - .06, Math.PI / 2 + .06), new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide })), gndC = uniform(new THREE.Color()); gnd.material.colorNode = gndC.mul(mix(.26, 1, smoothstep(-.40, .06, normalize(positionWorld).y))); eS.add(gnd); let envRT;
  const tiles = app.tiles = new Tiles(scene, mats, { radius: +(Q.get('r') || 2200), lod1: 1400, uploads: 2, detail: 1 }); const pools = app.pools = new Pools(scene, tiles); new Props(tiles, pools); const traffic = app.traffic = new Traffic(scene, tiles, pools, +(Q.get('cars') || 700)), people = app.people = new People(scene, tiles, +(Q.get('people') || 700)); await tiles.init(); const far = app.far = new Far(scene, tiles, mats.facade); await far.init(); new Bridges(scene);
  const state = app.state = { y: 2026, m: 6, d: 10, h: 16.5, weather: 'clear', exposure: 1 }; let dirty = true;
  const W = { clear: [.30, .35, .000030, 0, 1, 1], overcast: [.96, .9, .00011, 0, .06, .8], rain: [1, 1, .00026, 1, .03, .55], fog: [1, .8, .0016, .35, .05, .75] };
  function light() {
    const s = sunDirection(nyDate(state.y, state.m, state.d, state.h)), alt = s.alt * 180 / Math.PI, w = W[state.weather]; app.sun = s; U.sun.value.set(s.x, s.y, s.z); U.hour.value = state.h; U.wet.value = w[3]; U.haze.value = w[2];
    const day = THREE.MathUtils.smoothstep(alt, -7, 6), up = THREE.MathUtils.smoothstep(alt, -.8, 4); U.night.value = 1 - THREE.MathUtils.smoothstep(alt, -5, 5) * (state.weather === 'clear' ? 1 : .8);
    const am = 1 / (Math.max(Math.sin(s.alt), 0) + .15 * Math.pow(Math.max(alt, -3) + 3.885, -1.253)), ext = [Math.exp(-.085 * am), Math.exp(-.16 * am), Math.exp(-.33 * am)];
    const moon = up < .01; sun.color.setRGB(...(moon ? [.55, .68, 1] : ext)); sun.intensity = (moon ? .05 : 6.4 * up) * w[4]; const L = moon ? new THREE.Vector3(.4, .8, .3) : new THREE.Vector3(s.x, Math.max(s.y, .03), s.z); sun.position.copy(L.multiplyScalar(2000)); sun.target.position.set(0, 0, 0); U.sunCol.value.copy(sun.color);
    for (const k of [sky, eSky]) { k.sunPosition.value.set(s.x, s.y, s.z); k.cloudCoverage.value = w[0]; k.cloudDensity.value = w[1]; k.mieCoefficient.value = state.weather === 'clear' ? .004 : .02; k.rayleigh.value = 1.2; }
    const g = state.weather === 'clear' ? 0 : .7, low = 1 - THREE.MathUtils.smoothstep(alt, 0, 14), H = new THREE.Color(.74, .86, 1.00).lerp(new THREE.Color(.60, .45, .34), low * .7).lerp(new THREE.Color(.55, .57, .60), g).multiplyScalar(day * w[5]).add(new THREE.Color(.020, .023, .034)); U.horizon.value.copy(H); U.glow.value.copy(new THREE.Color(...ext)).multiplyScalar(up * w[4] * .9);
    hemi.intensity = .10 * day + .03; hemi.color.copy(H); hemi.groundColor.set(.32, .29, .25); gndC.value.copy(H).multiplyScalar(.72);
    const mo = state.m + state.d / 31; U.leaf.value = Math.min(THREE.MathUtils.smoothstep(mo, 4.2, 5.4), 1 - THREE.MathUtils.smoothstep(mo, 11.3, 12.2)); U.autumn.value = THREE.MathUtils.smoothstep(mo, 10.2, 11.2);
    renderer.toneMappingExposure = state.exposure * (moon ? 1.3 : THREE.MathUtils.lerp(1.3, .84, up)); const o = envRT; envRT = pm.fromScene(eS, 0, .1, 1000); scene.environment = envRT.texture; scene.environmentIntensity = 1; tiles.night = U.night.value > .05; o?.dispose(); dirty = false;
  }
  app.set = o => { Object.assign(state, o); dirty = true; };
  // post: depth/normal prepass data -> GTAO -> beauty -> temporal AA -> bloom
  const pipe = new THREE.RenderPipeline(renderer), post = !Q.has('nopost');
  if (post) {
    const pre = pass(scene, cam); pre.setMRT(mrt({ output: packNormalToRGB(normalView), velocity })); pre.transparent = false; const pn = sample(uv => unpackRGBToNormal(pre.getTextureNode().sample(uv).rgb)), pd = pre.getTextureNode('depth'), pv = pre.getTextureNode('velocity');
    const main = pass(scene, cam); const g = ao(pd, pn, cam); g.resolutionScale = .5; g.radius.value = 4; g.scale.value = 1.1; g.thickness.value = 2; g.samples.value = 12; g.useTemporalFiltering = true; if (!Q.has('noao')) main.contextNode = builtinAOContext(g.getTextureNode().sample(screenUV).r);
    const t = Q.has('notaa') ? main.getTextureNode() : traa(main, pd, pv, cam), b = bloom(t, .10, .6, 1.6); pipe.outputNode = Fn(() => { const c = max(t.add(b).rgb, 0).toVar(); c.assign(pow(c.div(.18), vec3(1.16)).mul(.18)); const l = dot(c, vec3(.2126, .7152, .0722)); return vec4(max(mix(vec3(l), c, 1.10), 0), 1); })(); app.bloom = b;
  }
  app.view = v => { const c = VIEWS[v] || v, [x, z] = ll(c.lat, c.lon); cam.position.set(x, c.y ?? app.groundAt?.(x, z) + c.g ?? 20, z); cam.rotation.set(c.pitch * Math.PI / 180, -c.yaw * Math.PI / 180, 0); cam.fov = c.fov || 60; cam.updateProjectionMatrix(); if (c.h) app.set({ h: c.h }); app.cur = c; };
  const ll = app.ll = (lat, lon) => { const kx = 111320 * Math.cos(40.748 * Math.PI / 180) * 1.0017, kz = 111046; return [(lon + 73.985656) * kx, -(lat - 40.748433) * kz]; };
  const ray = new THREE.Raycaster(); app.groundAt = (x, z) => { let y = null; for (const t of tiles.T.values()) if (t.gm && Math.abs(x - t.cx) <= 256 && Math.abs(z - t.cz) <= 256) { ray.set(new THREE.Vector3(x, 600, z), new THREE.Vector3(0, -1, 0)); const h = ray.intersectObject(t.gm)[0]; if (h) y = h.point.y; } return y ?? 15; };
  Object.assign(app, { renderer, scene, cam, sun, csm, sky, mats, THREE, U }); app.view(Q.get('v') || 'topofrock'); addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); });
  const ctl = app.ctl = new Controls(app, renderer.domElement, $('#ui')); let f = 0, last = performance.now(); const need = () => [...tiles.T.values()].filter(t => t.d < tiles.opt.radius).length; app.fps = [];
  renderer.setAnimationLoop(() => {
    const now = performance.now(), dt = Math.min((now - last) / 1000, .1); app.fps.push(now - last); if (app.fps.length > 240) app.fps.shift(); last = now; f++; U.time.value += dt; if (app.ready) ctl.update(dt); traffic.update(dt, cam.position, (x, z) => tiles.height(x, z)); people.update(dt, cam.position); pools.update(cam); app.tick?.(dt, f);
    tiles.update(cam.position, f); far.update(); if (dirty) light(); sky.position.copy(cam.position); app.pre?.(cam);
    if (!app.ready) { const k = need(); bar(.5 + .5 * Math.min(1, tiles.done / Math.max(1, k)), 'Building the city'); if (f > 5 && tiles.done >= k && !tiles.pending && far.done >= far.total) { app.ready = true; if (app.cur?.g != null) app.view(app.cur); $('#load').classList.add('done'); } }
    post ? pipe.render() : renderer.render(scene, cam);
  });
}
boot().catch(e => { err.push(String(e.stack || e)); $('#msg').textContent = 'Could not start: ' + e.message; console.error(e); });
