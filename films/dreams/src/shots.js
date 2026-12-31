import * as THREE from 'three';
import { makeHuman } from './human.js';
import { glowSprite, sparks, box } from './props.js';
import { kf, lerp, smooth, easeOut, easeIn, easeInOut, range, V, cam, place, shake, ikArm } from './anim.js';
import * as D from './dream.js';

export const DURATION = 46.4;
export const CAPTIONS = [
  [0.24, 'You dream'], [1.20, 'for about'], [1.84, 'two hours'], [2.96, 'every single night'],
  [4.72, 'So why is it'], [5.44, 'all gone'], [6.16, 'by breakfast?'],
  [7.44, 'Some people think'], [8.24, 'they just'], [8.64, "don't dream"],
  [9.76, 'But your brain'], [10.72, 'may be'], [11.20, 'throwing'], [11.76, 'them away'],
  [12.64, "When you're awake"], [13.68, 'a chemical called'], [14.80, 'noradrenaline'], [16.08, 'helps your brain'], [17.12, 'save memories'],
  [18.40, 'But in'], [18.72, 'dream sleep'], [19.60, 'the cells'], [20.16, 'that make it'], [20.80, 'go almost silent'],
  [22.56, 'So the dream'], [23.44, 'plays'], [24.16, 'but nobody'], [24.88, 'hits record!'],
  [26.16, 'And in mice'], [27.12, 'scientists found'], [28.16, 'cells that'], [28.80, 'switch on'], [29.60, 'in dream sleep'], [30.56, 'and help'], [31.12, 'erase memories'],
  [32.64, 'That might be'], [33.28, 'a good thing'],
  [34.32, 'Imagine'], [34.80, 'waking up'], [35.68, 'sure that'], [36.32, 'your giant goldfish'], [37.68, 'was real!'],
  [38.56, 'So if you want'], [39.20, 'to keep a dream'], [40.56, 'write it down'], [41.36, 'the second'], [42.08, 'you wake up'],
  [43.12, 'Because in'], [43.52, 'a few minutes'], [44.48, "it's gone", 45.7],
];
export const FADES = [[9.42, 9.56, 9.62, 9.78], [45.85, 46.25, 47, 48]];

function mood(scene, o) {
  const u = scene.userData.sky.material.uniforms;
  ['top', 'mid', 'horizon', 'floorC'].forEach((k, i) => u[k].value.set(o.sky[i]));
  scene.environmentIntensity = o.env; scene.children.filter(c => c.isHemisphereLight).forEach(h => { h.intensity = o.hemi; if (o.hemiC) h.color.set(o.hemiC); });
  scene.userData.key.color.set(o.keyC); scene.userData.key.intensity = o.key;
}
const NIGHT = { sky: [0x0f1c52, 0x1d3785, 0x3558b0, 0x2a4898], env: 0.42, hemi: 0.55, hemiC: 0x9fb8ff, keyC: 0xb9ccff, key: 1.7 };
const DREAM = { sky: [0x4a3db8, 0x8f6fe0, 0xffb3d1, 0xd9b0f2], env: 0.95, hemi: 0.85, keyC: 0xffe6d0, key: 2.4 };
const stars = (scene, seed = 3, n = 60) => { for (let i = 0; i < n; i++) { const a = Math.sin(i * 12.9 + seed) * 43758.5, b = Math.sin(i * 78.2 + seed) * 12543.1; const s = glowSprite(0xffffff, 0.22 + 0.3 * Math.abs(a % 1)); const th = (a % 1) * 3.2, ph = 0.08 + Math.abs(b % 1) * 0.85; s.position.set(Math.sin(th) * Math.cos(ph) * 40, Math.sin(ph) * 40, -Math.cos(th) * Math.cos(ph) * 40); scene.add(s); } };
const STAND = { lSh: [0.05, 0, 0.16], rSh: [0.05, 0, -0.16], lEl: [-0.25, 0, 0], rEl: [-0.25, 0, 0], lHip: [0, 0, 0.07], rHip: [0, 0, -0.07], lAn: [0, 0, -0.07], rAn: [0, 0, 0.07] };
const stand = (h, t, e = {}) => h.setPose({ ...STAND, ...e, chest: [Math.sin(t * 1.6) * 0.012 + (e.chest?.[0] || 0), e.chest?.[1] || 0, e.chest?.[2] || 0] });
// in bed: s = 0 lying, 1 sitting up
function bedPose(h, s, t, e = {}) {
  h.root.position.set(0, 0.665 - 0.95, -0.05); h.j.lKn.visible = h.j.rKn.visible = false;
  h.setPose({ spine: [lerp(-1.5, -0.12, s), 0, 0], chest: [Math.sin(t * 1.9) * 0.018 + 0.08, 0, 0], neck: [lerp(0.12, 0.02, s), 0, 0], head: [lerp(0.06, 0, s), 0, 0], lHip: [-1.52, 0, 0.06], rHip: [-1.52, 0, -0.06], lSh: [0.05, 0, 0.22], rSh: [0.05, 0, -0.22], lEl: [-0.3, 0, 0], rEl: [-0.3, 0, 0], ...e });
}
const wrist = (h, k) => h.j[k + 'Wr'].getWorldPosition(new THREE.Vector3());

// 1. Riding a giant goldfish through the clouds
function ride({ makeStage }) {
  const scene = makeStage({ shadowSize: 3 }); mood(scene, DREAM); stars(scene, 4, 40);
  const rig = new THREE.Group(); scene.add(rig); rig.position.y = 6;
  const f = D.goldfish(); f.scale.setScalar(1.75); rig.add(f);
  const h = makeHuman('pj'); rig.add(h.root); h.root.position.set(0, 0.62 - 0.95, 0.05);
  const cl = Array.from({ length: 16 }, (_, i) => { const c = D.cloud(i + 2, 0.7 + (i % 4) * 0.35); scene.add(c); const s = i % 2 ? 1 : -1; c.userData = { x: s * (2.3 + (i * 7 % 5) * 0.8), y: 6 - 2.4 + (i * 5 % 7) * 0.62, z: i * 1.55 }; return c; });
  const c = cam(40);
  return { scene, camera: c, update(t) {
    f.swim(t * 1.3, 1.1); rig.position.y = 6 + Math.sin(t * 2.2) * 0.1; rig.rotation.set(Math.sin(t * 2.2 + 1) * 0.07, 0, Math.sin(t * 1.5) * 0.09);
    const w = Math.sin(t * 7) * 0.22;
    h.setPose({ spine: [0.05, 0, 0], chest: [-0.12, 0, 0], neck: [-0.05, -0.3, 0], head: [-0.08, -0.15, 0], lSh: [-0.3, 0, 2.35 + w], rSh: [-0.3, 0, -2.35 + w], lEl: [-0.4, 0, 0], rEl: [-0.4, 0, 0], lHip: [-1.0, 0, 0.95], rHip: [-1.0, 0, -0.95], lKn: [1.15, 0, 0], rKn: [1.15, 0, 0] });
    h.setMouth(0.75 + 0.2 * Math.sin(t * 8), 1); h.setEyes(1.15, -0.2);
    cl.forEach(k => { const u = k.userData; let z = (u.z - t * 5.5) % 24.8; if (z < -12) z += 24.8; k.position.set(u.x, u.y, z - 6); });
    const k = easeOut(range(t, 0, 2.95)), s = shake(t, 2);
    place(c, [lerp(-1.5, -2.5, k) + s[0], 6 + lerp(0.95, 0.7, k) + s[1], lerp(3.1, 3.7, k)], [0, 6 + 0.5, 0.0]);
    return { bloom: 0.5 };
  } };
}
// bedroom with him in it
function room(makeStage, m = NIGHT, sz = 2.2) {
  const scene = makeStage({ shadowSize: sz, sunDir: [-3, 5, 2.5] }); mood(scene, m); if (m === NIGHT) stars(scene, 9, 50);
  const b = D.bed(), dv = D.duvet(), bs = D.bedside(), h = makeHuman('pj'); bs.position.set(-0.98, 0, -0.85); scene.add(b, dv, bs, h.root);
  const rug = new THREE.Mesh(new THREE.CylinderGeometry(1.75, 1.75, 0.02, 80), new THREE.MeshStandardMaterial({ color: 0xc94f43, roughness: 1 })); rug.position.y = 0.008; rug.receiveShadow = true; scene.add(rug);
  return { scene, h, b, dv, bs };
}
// 2. Asleep, the dream in a glowing bubble above him
function asleep({ makeStage }) {
  const { scene, h } = room(makeStage);
  const bub = new THREE.Group(); scene.add(bub); const f = D.goldfish(); f.scale.setScalar(0.42); bub.add(f); const sh = new THREE.Mesh(new THREE.SphereGeometry(0.36, 48, 32), D.glassMat(0xc9b8ff, 2.2, 0.1)); sh.renderOrder = 8; bub.add(sh);
  const small = [[-0.02, 1.0, -0.55, 0.03], [0.05, 1.13, -0.42, 0.055]].map(([x, y, z, r]) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 24, 16), sh.material); m.position.set(x, y, z); scene.add(m); return m; });
  const L = new THREE.PointLight(0xb79bff, 1.6, 4); scene.add(L); const c = cam(38);
  return { scene, camera: c, update(t) {
    bedPose(h, 0, t); h.setEyes(0); h.setMouth(0.1 + 0.08 * Math.sin(t * 2), 0.7);
    bub.position.set(0.02, 1.55 + Math.sin(t * 2) * 0.03, -0.25); f.rotation.y = t * 1.6 + 0.9; f.position.set(Math.sin(t * 1.6) * 0.06, 0, 0); f.swim(t * 1.4); L.position.copy(bub.position).add(V(0.75, 0.35, 0.75)); small.forEach((m, i) => m.scale.setScalar(1 + 0.12 * Math.sin(t * 4 + i)));
    const k = easeInOut(range(t, -0.3, 1.8)); place(c, [lerp(1.95, 1.7, k), lerp(1.95, 1.85, k), lerp(1.95, 1.6, k)], [-0.05, lerp(1.0, 1.06, k), -0.35]); return { bloom: 0.6 };
  } };
}
// 3. Breakfast: the fish above his head pops into nothing
function morning({ makeStage }) {
  const scene = makeStage({ shadowSize: 2 }); const h = makeHuman('pj'); scene.add(h.root); h.root.position.set(0, -0.36, -0.5); const tb = D.breakfast(); scene.add(tb);
  const st = box(0.42, 0.05, 0.42, h.M.wood, [0, 0.46, -0.55]); st.castShadow = true; scene.add(st); for (const x of [-0.17, 0.17]) for (const z of [-0.72, -0.38]) scene.add(box(0.035, 0.45, 0.035, h.M.woodDark, [x, 0.225, z]));
  const sp = D.spoon(); h.j.rWr.add(sp); sp.position.set(0, -0.07, 0.02); sp.rotation.set(1.6, 0, 0.3);
  const f = D.goldfish(); f.scale.setScalar(0.5); f.position.set(0.0, 1.66, -0.42); f.rotation.y = 1.15; scene.add(f); const dis = D.dissolvable(f, 0xffb040, 14), mt = D.motes(D.samplePoints(f, 260), { size: 0.035, rise: 0.35, spread: 0.3, life: 1.3, stagger: 0.55 }); scene.add(mt); const c = cam(36), TP = 0.82;
  return { scene, camera: c, update(t) {
    const g = smooth(range(t, TP + 0.35, TP + 0.7)); f.swim(t); f.position.y = 1.66 + Math.sin(t * 2.4) * 0.02; dis(easeIn(range(t, TP - 0.25, TP + 0.75)) ** 0.6); mt.update(t - TP + 0.15);
    const up = smooth(range(t, 0, 0.6));
    h.setPose({ spine: [0.12, 0, 0], neck: [lerp(0.12, -0.12, g), 0, 0], head: [lerp(0.1, -0.12, g), 0, 0.12 * g], lHip: [-1.5, 0, 0.12], rHip: [-1.5, 0, -0.12], lKn: [1.5, 0, 0], rKn: [1.5, 0, 0], lSh: [-0.4, 0, 0.25], lEl: [-1.0, 0, 0], rSh: [-0.4, 0, -0.25] });
    ikArm(h, 'r', V(-0.13, lerp(0.98, 1.05, up), -0.1), V(-0.8, 0.8, -0.5), V(0.4, 0.6, 0.6)); ikArm(h, 'l', V(0.24, 0.86, -0.12), V(0.8, 0.8, -0.5), V(0, 0.3, 1));
    h.setEyes(lerp(0.72, 1.2, g), 0, lerp(-0.25, 0.4, g)); h.setMouth(0.35 * g);
    const k = easeInOut(range(t, 0, 2.8)); place(c, [lerp(0.45, 0.3, k), lerp(1.55, 1.48, k), lerp(2.05, 1.7, k)], [0, 1.27, -0.3]); return { bloom: 0.6 };
  } };
}
// 4. Shrug
function shrug({ makeStage }) {
  const scene = makeStage({ shadowSize: 2 }); const h = makeHuman('pj'); scene.add(h.root); const c = cam(34);
  return { scene, camera: c, update(t) {
    const u = smooth(range(t, 0.15, 0.5)) * (1 - 0.75 * smooth(range(t, 1.7, 2.1))), n = Math.sin(range(t, 1.1, 2.3) * Math.PI * 4) * 0.28 * (t > 1.1 ? 1 : 0);
    stand(h, t, { neck: [0, n * 0.6, 0.1 * u], head: [0, n * 0.6, 0.13 * u] }); h.j.lSh.position.y = h.j.rSh.position.y = 0.26 + 0.045 * u;
    for (const [k, s] of [['l', 1], ['r', -1]]) ikArm(h, k, V(s * lerp(0.27, 0.5, u), lerp(0.85, 1.2, u), lerp(0.05, 0.22, u)), V(s * 0.6, 0.7, -0.5), V(0, lerp(0.1, 1, u), 0.4)); h.j.lWr.rotation.z = 1.1 * u; h.j.rWr.rotation.z = -1.1 * u;
    h.setEyes(lerp(1, 0.75, u), Math.sin(t * 2) * 0.2, 0.25 * u); h.setMouth(0.02, -0.5); const k = easeInOut(range(t, 0, 2.3)); place(c, [lerp(-0.18, -0.08, k), 1.45, lerp(3.1, 2.75, k)], [0, 1.27, 0]); return {};
  } };
}
// 5. See-through head: a goldfish is thrown out of the brain into a bin
function xhead({ makeStage }) {
  const scene = makeStage({ shadowSize: 1.4, sunDir: [-3, 5, 4] }); const h = makeHuman('pj'); scene.add(h.root); const H = h.j.head;
  H.traverse(o => { if (o.isMesh && (o.material === h.M.hair || o === h.parts['lid1'] || o === h.parts['lid-1'] || o === h.parts['lidB1'] || o === h.parts['lidB-1'])) o.visible = o === h.parts['brow1'] || o === h.parts['brow-1']; });
  const gl = D.glassMat(0xa8d8ff, 1.8, 0.1), list = []; H.traverse(o => { if (o.isMesh && o.material === h.M.skin) list.push(o); }); D.toGlass(list, gl);
  const b = D.brain(); b.scale.set(0.078, 0.078, 0.074); b.position.set(0, 0.137, -0.012); H.add(b);
  const bn = D.bin(); const tb = D.table(1.18, 0.22); tb.position.set(0.36, 0, 0.14); scene.add(tb); bn.scale.setScalar(0.62); bn.position.set(0.36, 1.18, 0.14); scene.add(bn);
  const fs = [0, 1, 2].map(() => { const f = D.goldfish(); scene.add(f); return f; }); const gw = glowSprite(0xffa040, 0.2); scene.add(gw); const c = cam(30); const T0 = [0.75, 1.35, 1.95];
  return { scene, camera: c, update(t) {
    const kick = T0.reduce((a, q) => a + (t > q ? Math.exp(-(t - q) * 7) * Math.sin((t - q) * 22) : 0), 0);
    stand(h, t, { neck: [0, 0.12, -0.04 * kick], head: [0, 0.1, -0.09 * kick] }); h.setEyes(1.5, 0.55 * smooth(range(t, 0.5, 0.9)), -0.1); h.setMouth(0.12 + 0.35 * Math.max(0, kick), 0); h.root.updateMatrixWorld(true);
    b.scale.setScalar(0.077 * (1 + 0.05 * kick)); const from = H.localToWorld(V(0.04, 0.13, 0.0)); gw.position.copy(from); gw.material.opacity = 0.25 + 0.6 * T0.reduce((a, q) => a + Math.exp(-(((t - q) / 0.12) ** 2)), 0);
    fs.forEach((f, i) => { const u = (t - T0[i]) / 0.55; f.visible = u > -0.6 && u < 1; const k = Math.max(0, u), to = V(0.36, 1.28, 0.14); f.position.lerpVectors(from, to, k); f.position.y += 0.26 * 4 * k * (1 - k) * 0.55; f.scale.setScalar(lerp(0.04, 0.12, smooth(range(u, -0.6, 0.35))) * (1 - 0.55 * smooth(range(u, 0.7, 1)))); f.rotation.set(k * 5, 1.4, k * 3); f.swim(t * 3, 1.5); });
    T0.forEach(q => { const k = t - q - 0.55; if (k > 0) bn.rotation.z = Math.exp(-k * 8) * Math.sin(k * 40) * 0.08; });
    const k = easeInOut(range(t, 0, 2.9)); place(c, [lerp(0.14, 0.28, k), lerp(1.66, 1.62, k), lerp(2.05, 1.9, k)], [lerp(0.15, 0.18, k), lerp(1.5, 1.46, k), 0.03]); return { bloom: 0.5 };
  } };
}
// cutaway brain: shared by shots 6 and 7
function cut(makeStage, night) {
  const scene = makeStage({ shadowSize: 2.4, sunDir: [6, 5, 3] }); scene.children.filter(o => o.isMesh && o.material.isShadowMaterial).forEach(o => { o.visible = false; });
  if (night) { mood(scene, NIGHT); scene.userData.key.intensity = 1.5; scene.environmentIntensity = 0.45; }
  const b = D.halfBrain(); scene.add(b); const lc = b.LC, X = 0.06;
  const ends = [V(X, 0.52, 0.55), V(X, 0.62, 0.1), V(X, 0.5, -0.45), V(X, 0.08, 0.82), V(X, -0.02, -0.33)], mids = [V(X, 0.12, 0.38), V(X, 0.26, 0.16), V(X, 0.12, -0.3), V(X, -0.16, 0.42), V(X, -0.22, -0.26)];
  const cv = ends.map((e, i) => new THREE.CatmullRomCurve3([lc.clone(), V(X, -0.3, -0.08), mids[i], e])); const tm = new THREE.MeshStandardMaterial({ color: 0x1fb6c9, emissive: 0x18c8e8, emissiveIntensity: 0.6, roughness: 0.4 }); cv.forEach(q => scene.add(D.tube(q, 0.012, tm)));
  const cell = new THREE.Mesh(new THREE.SphereGeometry(0.07, 32, 24), new THREE.MeshStandardMaterial({ color: 0x25d0ea, emissive: 0x18d0ff, emissiveIntensity: 2, roughness: 0.3 })); cell.position.copy(lc); scene.add(cell); const g1 = glowSprite(0x40d8ff, 0.7); g1.position.copy(lc).setX(0.14); scene.add(g1);
  const bd = D.beads(cv, 15, 0x3fe6ff, 0.033); scene.add(bd); return { scene, b, tm, cell, g1, bd };
}
// 6. Awake: noradrenaline flows, memories get locked in gold
function saving({ makeStage }) {
  const { scene, tm, cell, g1, bd } = cut(makeStage, false); const cs = ['cake', 'beach', 'dog'].map(k => { const c = D.card(k); scene.add(c); c.scale.setScalar(0.62); return c; });
  const slot = [V(0.35, 1.06, 0.5), V(0.38, 1.16, 0.0), V(0.35, 1.06, -0.5)], sp = slot.map((p, i) => { const s = sparks(60, { speed: 0.9, spread: 1.5, gravity: -1, life: 0.7, size: 0.05, seed: 30 + i, dir: V(1, 0.4, 0) }); s.position.copy(p); scene.add(s); return s; }); const TS = [4.3, 4.6, 4.9]; const c = cam(34);
  return { scene, camera: c, update(t) {
    const on = smooth(range(t, 1.2, 1.9)); tm.emissiveIntensity = 0.15 + 1.1 * on; const p = 1 + 0.18 * Math.sin(t * 9) * on; cell.scale.setScalar((0.8 + 0.35 * on) * p); cell.material.emissiveIntensity = 0.3 + 2.2 * on; g1.scale.setScalar(0.3 + 0.55 * on * p); g1.material.opacity = 0.1 + 0.42 * on;
    bd.update(t, 0.75, b => b > 1.4 ? 1 : 0);
    cs.forEach((k, i) => { const u = easeOut(range(t, 0.1 + i * 0.28, 0.9 + i * 0.28)), g = smooth(range(t, TS[i], TS[i] + 0.25)), q = slot[i]; k.position.set(q.x + 0.5 * (1 - u), q.y + (1 - u) * 1.2 + Math.sin(t * 2 + i) * 0.015 * (1 - g), q.z); k.rotation.set(0, Math.PI / 2 + (1 - u) * 1.5 + (1 - g) * Math.sin(t * 2.2 + i * 2) * 0.12, (1 - i) * -0.1 * (1 - g)); k.scale.setScalar(0.62 * (1 + 0.22 * Math.sin(Math.PI * range(t, TS[i], TS[i] + 0.3)))); k.save(g); sp[i].update(t - TS[i]); });
    const k = kf(t, [[0, [6.1, 0.25, 0.7, 0.18]], [1.5, [4.6, -0.1, 0.3, -0.18]], [2.7, [4.3, -0.1, 0.2, -0.14]], [4.1, [6.1, 0.2, 0.45, 0.16]], [5.8, [5.8, 0.25, 0.3, 0.18]]], easeInOut); place(c, [k[0], k[1] + 0.2, k[2]], [0, k[3], -0.02]); return { bloom: 0.75 };
  } };
}
// 7. Dream sleep: the same cells go quiet, the goldfish memory never locks
function quiet({ makeStage }) {
  const { scene, tm, cell, g1, bd } = cut(makeStage, true); const cd = D.card('fish'); scene.add(cd); cd.scale.setScalar(0.85); cd.position.set(0.38, 1.12, 0.05); cd.rotation.y = Math.PI / 2; const dis = D.dissolvable(cd, 0x9f8bff, 11), mt = D.motes(D.samplePoints(cd, 220), { color: 0xa89aff, size: 0.05, rise: 0.4, life: 1.2, stagger: 0.5 }); scene.add(mt); const L = new THREE.PointLight(0xffe0c0, 3, 6); L.position.set(3.2, 3.0, 0.05); cd.traverse(o => { if (o.isMesh) { o.material.clearcoat = 0; o.material.roughness = 0.85; } }); scene.add(L); const c = cam(34);
  return { scene, camera: c, update(t) {
    const off = smooth(range(t, 1.4, 2.9)), fl = t > 1.4 && t < 2.9 ? 0.6 + 0.4 * Math.sign(Math.sin(t * 31)) : 1, on = (1 - off) * fl; tm.emissiveIntensity = 0.04 + on; tm.color.set(0x1fb6c9).lerp(new THREE.Color(0x55606e), off); cell.material.color.set(0x25d0ea).lerp(new THREE.Color(0x4a5563), off); cell.material.emissiveIntensity = 2.2 * on; cell.scale.setScalar(1.1 - 0.3 * off); g1.scale.setScalar(0.9); g1.material.opacity = 0.7 * on;
    bd.update(t, 0.7, b => b < 1.2 ? 1 : b < 2.3 ? 0.25 : 0.05);
    const a = easeOut(range(t, 0, 0.5)), f = range(t, 2.4, 4.1); cd.position.y = 1.12 + (1 - a) * 0.8 + Math.sin(t * 2) * 0.02 - 0.05 * f; cd.rotation.set(0, Math.PI / 2 + Math.sin(t * 1.8) * 0.12, 0.16 * easeIn(f)); dis(easeIn(range(t, 2.7, 4.1)) ** 0.75); mt.update(t - 2.9);
    const k = easeInOut(range(t, 0.2, 2.6)), s = shake(t, 1); place(c, [lerp(6.0, 5.6, k) + s[0], 0.4 + s[1], lerp(0.2, -0.35, k)], [0, lerp(0.17, 0.15, k), -0.02]); return { bloom: 0.75 };
  } };
}
// 8. The dream plays, the cameraman is asleep
function norecord({ makeStage }) {
  const scene = makeStage({ shadowSize: 2.8, sunDir: [-2.5, 6, 4] }); mood(scene, { ...DREAM, env: 0.75, key: 2.2 }); const f = D.goldfish(); scene.add(f); f.scale.setScalar(1.35);
  const cm = D.movieCam(); cm.position.set(0.25, 0, 0.75); cm.rotation.y = Math.PI + 0.12; scene.add(cm); const ch = D.chair(), h = makeHuman('pj'); const q = new THREE.Group(); q.position.set(-0.42, 0, 0.95); q.rotation.y = 0.55; scene.add(q); q.add(ch, h.root); h.root.position.set(0, 0.71 - 0.95, -0.02); const c = cam(38);
  for (const [i, x, y, z] of [[1, -1.9, 1.0, -3.2], [2, 1.9, 0.7, -3.4], [3, 1.4, 2.7, -4], [4, -1.5, 3, -4]]) { const k = D.cloud(i + 20, 0.8); k.position.set(x, y, z); scene.add(k); }
  return { scene, camera: c, update(t) {
    f.position.set(-0.05 + Math.sin(t * 1.4) * 0.25, 2.05 + Math.sin(t * 2.6) * 0.1, -1.9); f.rotation.set(0, 1.25 + Math.sin(t * 1.4 + 1.5) * 0.5, Math.sin(t * 2) * 0.12); f.swim(t * 1.4, 1.2);
    h.setPose({ spine: [-0.12, 0, 0], chest: [0.1 + Math.sin(t * 2.4) * 0.03, 0, 0.05], neck: [-0.25, 0.1, 0.2], head: [-0.25 + Math.sin(t * 2.4) * 0.04, 0.1, 0.2], lHip: [-1.45, 0, 0.16], rHip: [-1.45, 0, -0.16], lKn: [1.2, 0, 0], rKn: [1.3, 0, 0], lSh: [0.1, 0, 0.45], rSh: [0.1, 0, -0.45], lEl: [-0.7, 0, 0], rEl: [-0.7, 0, 0] }); h.setEyes(0); h.setMouth(0.4 + 0.25 * Math.sin(t * 2.4), 0);
    cm.lampM.emissiveIntensity = 0; const k = easeInOut(range(t, 1.35, 2.3)), s = shake(t, 0.8); place(c, [lerp(0.1, -0.02, k) + s[0], lerp(1.8, 1.55, k) + s[1], lerp(4.9, 3.35, k)], [lerp(-0.05, -0.08, k), lerp(1.3, 1.18, k), lerp(0, 0.8, k)]); return { bloom: 0.4 };
  } };
}
// 9. Mouse asleep, then see-through with its cells switching on
function mouseShot(phase) { return ({ makeStage }) => {
  const scene = makeStage({ shadowSize: 1, sunDir: [-2, 5, 3] }); mood(scene, { ...NIGHT, env: 0.6, hemi: 0.75, key: 2.1 }); stars(scene, 7, 40);
  const cu = D.shadow(new THREE.Mesh(new THREE.SphereGeometry(0.5, 64, 32), new THREE.MeshStandardMaterial({ color: 0x8a3fa0, roughness: 0.9 }))); cu.scale.set(0.86, 0.17, 0.86); cu.position.y = -0.045; scene.add(cu);
  const m = D.mouse(); m.rotation.y = 0.95; m.position.y = 0.035; scene.add(m); const cd = D.card('maze'); scene.add(cd); cd.scale.setScalar(0.4); cd.position.set(0.06, 0.52, 0.02); const c = cam(32); let cells = [], bd, dis, mt, gl;
  if (phase) {
    D.toGlass(m.skin, D.glassMat(0xcfe0ff, 1.7, 0.12)); const b = D.brain(); b.scale.set(0.062, 0.062, 0.07); b.position.set(0, 0.135, 0.165); m.add(b); b.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.5; } });
    for (let i = 0; i < 9; i++) { const s = new THREE.Mesh(new THREE.SphereGeometry(0.0085, 16, 12), new THREE.MeshStandardMaterial({ color: 0x803030, emissive: 0xff2a1a, emissiveIntensity: 0, roughness: 0.3, depthTest: false, transparent: true })); s.renderOrder = 30; s.position.set(Math.cos(i * 2.4) * 0.016 * Math.sqrt(i / 3), 0.098 + Math.sin(i * 1.7) * 0.008, 0.185 + Math.sin(i * 2.4) * 0.018 * Math.sqrt(i / 3)); m.add(s); cells.push(s); }
    gl = glowSprite(0xff3a20, 0.12); gl.position.set(0, 0.1, 0.185); gl.material.depthTest = false; gl.renderOrder = 31; m.add(gl); m.updateMatrixWorld(true);
    const A = m.localToWorld(V(0, 0.11, 0.18)); const cv = [-1, 0, 1].map(s => new THREE.CatmullRomCurve3([A, V(A.x + s * 0.05, 0.27, A.z), V(0.06 + s * 0.06, 0.38, 0.06), V(0.06 + s * 0.09, 0.5 + 0.04 * (1 - Math.abs(s)), 0.05)])); bd = D.beads(cv, 9, 0xff3a22, 0.0085); scene.add(bd);
    dis = D.dissolvable(cd, 0xff5030, 26); mt = D.motes(D.samplePoints(cd, 200), { color: 0xff8060, size: 0.022, rise: 0.16, spread: 0.12, life: 1.0, stagger: 0.8 }); scene.add(mt);
  }
  return { scene, camera: c, update(t) {
    m.breathe(t); cd.rotation.set(0, 0.12 * Math.sin(t * 1.7), 0.05 * Math.sin(t * 1.3)); cd.position.y = 0.52 + Math.sin(t * 2) * 0.008;
    if (phase) { const on = i => smooth(range(t, 0.45 + i * 0.07, 0.6 + i * 0.07)); cells.forEach((s, i) => { s.material.emissiveIntensity = on(i) * (2.4 + Math.sin(t * 11 + i) * 0.8); s.scale.setScalar(1 + 0.3 * on(i)); }); gl.material.opacity = 0.8 * on(6); gl.scale.setScalar(0.13 + 0.02 * Math.sin(t * 9)); bd.update(t, 0.9, b => b > 1.2 ? 1 : 0); dis(easeInOut(range(t, 2.4, 4.0))); mt.update(t - 2.6);
      const k = easeInOut(range(t, 0, 1.6)), z = easeInOut(range(t, 1.9, 2.8)); place(c, [lerp(0.38, 0.3, k) - 0.05 * z, lerp(0.44, 0.42, k) + 0.04 * z, lerp(1.7, 1.5, k) + 0.2 * z], [0.06, lerp(0.28, 0.27, k) + 0.03 * z, 0.05]);
    } else { const k = easeInOut(range(t, 0, 2.3)); place(c, [lerp(0.72, 0.42, k), lerp(0.5, 0.44, k), lerp(1.7, 1.4, k)], [0.03, 0.27, 0.02]); }
    return { bloom: 0.8 };
  } };
}; }
// 10. "A good thing", then the saddle and the tiny fish
function saddleShot({ makeStage }) {
  const scene = makeStage({ shadowSize: 2 }); const h = makeHuman('pj'); scene.add(h.root); h.root.position.set(-0.2, 0, 0); h.root.rotation.y = 0.2; const tb = D.table(0.98, 0.25), bw = D.fishbowl(), f = D.goldfish(); tb.position.set(0.36, 0, 0.3); bw.position.set(0.36, 0.98, 0.3); f.scale.setScalar(0.16); scene.add(tb, bw, f); const sd = D.saddle(); scene.add(sd); const c = cam(34);
  return { scene, camera: c, update(t) {
    const say = smooth(range(t, 1.5, 1.9)), look = smooth(range(t, 3.1, 3.6)), sad = smooth(range(t, 4.9, 5.4));
    stand(h, t, { neck: [0.1 * look, 0.35 * look, 0], head: [0.22 * look, 0.35 * look, 0.12 * sad], chest: [0.05 * look, 0.1 * look, 0] });
    sd.position.set(-0.17 + 0.05 * look, lerp(1.15, 1.19, say) + Math.abs(Math.sin(t * 6)) * 0.02 * say * (1 - look), 0.34); sd.rotation.set(0.25, 0.45, 0); sd.updateMatrixWorld(true);
    ikArm(h, 'l', sd.localToWorld(V(0.17, -0.06, 0.02)), V(0.7, 0.8, -0.4), V(-1, 0.2, 0.4)); ikArm(h, 'r', sd.localToWorld(V(-0.17, -0.06, 0.02)), V(-1, 0.8, -0.4), V(1, 0.2, 0.4));
    f.position.set(0.36 + Math.sin(t * 1.5) * 0.045, 1.135 + Math.sin(t * 2.3) * 0.012, 0.3 + Math.cos(t * 1.5) * 0.03); f.rotation.y = 1.2 + 0.5 * Math.sin(t * 1.5 + 1); f.swim(t * 2);
    const blink = Math.exp(-(((t - 4.3) / 0.07) ** 2)) + Math.exp(-(((t - 4.6) / 0.07) ** 2)); h.setEyes(Math.max(0, lerp(1.1, 0.95, look) - blink), 0.25 * look, -0.25 * look); h.setMouth(lerp(0.25, 0.04, look), lerp(1, -0.4, sad));
    const k = easeInOut(range(t, 3.0, 4.2)), a = range(t, 0, 3); place(c, [lerp(lerp(-0.35, -0.28, a), 0.2, k), lerp(1.6, 1.5, k), lerp(lerp(2.2, 2.0, a), 2.65, k)], [lerp(-0.17, 0.08, k), lerp(1.3, 1.2, k), 0.1]); return {};
  } };
}
const DAWN = { sky: [0x3f86d8, 0x7db4ec, 0xffd9b8, 0xe6d3cf], env: 0.8, hemi: 0.7, keyC: 0xffe0b8, key: 2.5 };
// 11. Bolt upright, grab the notebook
function wake({ makeStage }) {
  const { scene, h } = room(makeStage, DAWN); const nb = D.notebook(), pc = D.pencil(); scene.add(nb, pc); const f = D.goldfish(); f.scale.setScalar(0.45); f.position.set(0.05, 1.86, -0.62); scene.add(f); const c = cam(38);
  return { scene, camera: c, update(t) {
    const u = t < 0.55 ? 0 : easeOut(range(t, 0.55, 0.85)) * 1.0 + 0.09 * Math.sin(range(t, 0.85, 1.3) * Math.PI) , g = smooth(range(t, 1.35, 1.8)); bedPose(h, Math.min(1.09, u), t, { neck: [0.02 + 0.22 * g, 0, 0], head: [0.16 * g, 0, 0] });
    f.swim(t * 1.4); f.position.y = 1.86 + Math.sin(t * 2.4) * 0.03; f.rotation.y = 0.8 + 0.4 * Math.sin(t);
    nb.position.set(0.03, lerp(0.55, 1.0, g), lerp(0.5, 0.34, g)); nb.rotation.set(-0.95, Math.PI, 0, 'YXZ'); nb.visible = g > 0.02; nb.updateMatrixWorld(true); const w = t * 14, tip = nb.localToWorld(V(0.02 + Math.sin(w) * 0.035, 0.05 + Math.sin(t * 5) * 0.02, 0.004)); pc.visible = nb.visible; pc.position.copy(tip); pc.rotation.set(-0.5, 0, 0.5);
    if (g > 0) { ikArm(h, 'l', V(lerp(0.3, 0.17, g), lerp(0.75, 1.0, g), lerp(0.1, 0.3, g)), V(0.8, 0.6, -0.4), V(0, 0.3, 1)); ikArm(h, 'r', V(lerp(-0.3, tip.x - 0.06, g), lerp(0.75, tip.y + 0.09, g), lerp(0.1, tip.z - 0.07, g)), V(-0.8, 0.7, -0.3), V(0.2, -0.4, 1)); }
    h.setEyes(u > 0.2 ? lerp(1.35, 1.0, g) : 0, 0, -0.35 * g); h.setMouth(u > 0.2 ? 0.55 * (1 - g) + 0.05 : 0.05, 0.6 * g); const k = easeOut(range(t, 0.5, 1.1)), q = easeInOut(range(t, 1.3, 2.9)), s = shake(t, 1); place(c, [lerp(1.15, 0.7, k) - 0.12 * q, lerp(1.8, 1.65, k) + s[1], lerp(1.75, 1.85, k) - 0.35 * q], [0.02, lerp(1.15, 1.32, k), -0.3]); return { bloom: 0.4 };
  } };
}
// 12. The drawing
function writing({ makeStage }) {
  const scene = makeStage({ shadowSize: 0.7, sunDir: [-2, 5, 1.5] }); mood(scene, DAWN); const dv = D.duvet(); dv.position.set(0.25, -0.62, -0.4); scene.add(dv); const nb = D.notebook(), pc = D.pencil(); nb.rotation.x = -Math.PI / 2; nb.position.y = 0.12; scene.add(nb, pc); const h = makeHuman('pj'); scene.add(h.root); h.root.position.set(-0.12, -1.02, 0.52); h.root.rotation.y = Math.PI; h.j.head.visible = false; h.j.neck.visible = false; const c = cam(34);
  return { scene, camera: c, update(t) {
    nb.draw(0.12 + 0.88 * range(t, 0, 1.75)); nb.updateMatrixWorld(true); const p = nb.localToWorld(nb.tip.clone()); pc.position.copy(p); pc.rotation.set(0.45, 0, -0.55 + Math.sin(t * 17) * 0.04);
    h.setPose({}); ikArm(h, 'r', V(p.x + 0.075, p.y + 0.1, p.z + 0.09), V(0.8, 0.2, 0.7), V(-0.3, -0.9, -0.3)); const k = easeInOut(range(t, 0, 1.9)); place(c, [lerp(-0.08, -0.04, k), lerp(0.88, 0.82, k), lerp(0.42, 0.36, k)], [-0.015, 0.12, lerp(0.05, 0.06, k)]); return {};
  } };
}
// 13. The giant goldfish falls apart in the morning light, the drawing stays
function gone({ makeStage }) {
  const { scene, h } = room(makeStage, DAWN, 3); const f = D.goldfish(); f.scale.setScalar(1.15); f.position.set(0, 2.0, -0.15); f.rotation.y = 0.75; scene.add(f); f.swim(0); const dis = D.dissolvable(f, 0xffc050, 6), mt = D.motes(D.samplePoints(f, 600), { size: 0.06, rise: 0.5, spread: 0.4, life: 1.7, stagger: 0.9 }); scene.add(mt); const nb = D.notebook(); nb.draw(1); scene.add(nb); const c = cam(40);
  return { scene, camera: c, update(t) {
    const g = smooth(range(t, 0.7, 1.5)); f.swim(t * 1.3); f.position.y = 2.0 + Math.sin(t * 2) * 0.04; dis(range(t, 0.55, 2.0)); mt.update(t - 0.6); const e = smooth(range(t, 2.0, 2.5));
    bedPose(h, 1, t, { neck: [-0.22 + 0.15 * e, 0.05, 0], head: [-0.25 + 0.2 * e, 0.05, 0.08 * e] }); nb.position.set(0.0, 1.02, 0.3); nb.rotation.set(0.12, 0.12, 0); ikArm(h, 'l', V(0.19, 0.93, 0.27), V(0.8, 0.6, -0.4), V(-0.4, 0.3, 1)); ikArm(h, 'r', V(-0.19, 0.93, 0.27), V(-0.8, 0.6, -0.4), V(0.4, 0.3, 1));
    h.setEyes(1.15 - 0.2 * e, 0.05, 0.4 * (1 - e)); h.setMouth(0.3 * g * (1 - e) + 0.03, 0.7 * e); const k = easeInOut(range(t, 0, 3.3)); place(c, [lerp(0.75, 0.5, k), lerp(1.75, 1.6, k), lerp(3.9, 3.1, k)], [0, lerp(1.3, 1.1, k), -0.1]); return { bloom: 0.7 };
  } };
}
const T = [[0, ride], [2.88, asleep], [4.6, morning], [7.34, shrug], [9.6, xhead], [12.5, saving], [18.3, quiet], [22.44, norecord], [26.04, mouseShot(0)], [28.1, mouseShot(1)], [32.5, saddleShot], [38.44, wake], [41.3, writing], [43.02, gone]];
export const SHOTS = T.map(([start, build], i) => ({ start, end: T[i + 1]?.[0] ?? 60, build }));
