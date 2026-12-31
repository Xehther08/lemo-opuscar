// Props for "Why does your brain forget dreams?"
import * as THREE from 'three';
import { materials } from './materials.js';
import { rng } from './textures.js';
import { clamp, lerp, smooth, V } from './anim.js';

export const shadow = (o, r = true) => { o.traverse(c => { if (c.isMesh) { c.castShadow = true; c.receiveShadow = r; } }); return o; };
const std = (color, roughness = 0.7, o = {}) => new THREE.MeshStandardMaterial({ color, roughness, ...o });
const mesh = (g, m, p = [0, 0, 0], r = [0, 0, 0], s = [1, 1, 1]) => { const x = new THREE.Mesh(g, m); x.position.set(...p); x.rotation.set(...r); x.scale.set(...s); return x; };
const ball = (r, m, p, s, seg = 32) => mesh(new THREE.SphereGeometry(r, seg, Math.round(seg * 0.75)), m, p, [0, 0, 0], s);
const cyl = (a, b, h, m, p, r, seg = 32) => mesh(new THREE.CylinderGeometry(a, b, h, seg), m, p, r);
export function rbox(w, h, d, rad, mat, p, r) {
  const s = new THREE.Shape(), x = w / 2 - rad, y = h / 2 - rad;
  s.absarc(x, y, rad, 0, Math.PI / 2); s.absarc(-x, y, rad, Math.PI / 2, Math.PI); s.absarc(-x, -y, rad, Math.PI, 1.5 * Math.PI); s.absarc(x, -y, rad, 1.5 * Math.PI, 2 * Math.PI);
  const b = Math.min(rad, d / 2) * 0.6;
  const g = new THREE.ExtrudeGeometry(s, { depth: d - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b * 0.6, bevelOffset: -b * 0.6, bevelSegments: 4, curveSegments: 8 });
  g.translate(0, 0, -(d - 2 * b) / 2); return mesh(g, mat, p, r);
}
function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}

// ---------- noise ----------
const h3 = (x, y, z) => { const n = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return n - Math.floor(n); };
export function n3(x, y, z) {
  const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z); let f = x - i, g = y - j, h = z - k;
  f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); h = h * h * (3 - 2 * h);
  const m = (a, b, t) => a + (b - a) * t;
  return m(m(m(h3(i, j, k), h3(i + 1, j, k), f), m(h3(i, j + 1, k), h3(i + 1, j + 1, k), f), g), m(m(h3(i, j, k + 1), h3(i + 1, j, k + 1), f), m(h3(i, j + 1, k + 1), h3(i + 1, j + 1, k + 1), f), g), h);
}

// ---------- dissolve: give a group its own materials that burn away with noise ----------
export function dissolvable(group, color = 0xffc060, scale = 9) {
  const u = { value: 0 }, map = new Map();
  group.traverse(c => {
    if (!c.isMesh) return;
    if (!map.has(c.material)) {
      const m = c.material.clone();
      m.onBeforeCompile = sh => {
        sh.uniforms.uDis = u; sh.uniforms.uDisC = { value: new THREE.Color(color) };
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vDP;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvDP=(modelMatrix*vec4(position,1.)).xyz;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
          varying vec3 vDP; uniform float uDis; uniform vec3 uDisC;
          float dh(vec3 p){ return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453); }
          float dn(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f);
            return mix(mix(mix(dh(i),dh(i+vec3(1,0,0)),f.x),mix(dh(i+vec3(0,1,0)),dh(i+vec3(1,1,0)),f.x),f.y),mix(mix(dh(i+vec3(0,0,1)),dh(i+vec3(1,0,1)),f.x),mix(dh(i+vec3(0,1,1)),dh(i+vec3(1,1,1)),f.x),f.y),f.z); }`)
          .replace('#include <dithering_fragment>', `#include <dithering_fragment>
          if(uDis>0.001){ float q=dn(vDP*${scale.toFixed(1)})*.65+dn(vDP*${(scale * 3).toFixed(1)})*.35; float e=q-uDis*1.15+.07; if(e<0.) discard; gl_FragColor.rgb+=uDisC*3.*(1.-smoothstep(0.,.07,e)); }`);
      };
      m.customProgramCacheKey = () => 'dis' + color + scale; map.set(c.material, m);
    }
    c.material = map.get(c.material);
  });
  return v => { u.value = v; group.visible = v < 0.999; };
}
// motes that leave a surface and rise (deterministic). pts: array of Vector3 (world)
export function motes(points, { color = 0xffc070, size = 0.03, rise = 0.5, spread = 0.35, life = 1.5, stagger = 0.6, seed = 5 } = {}) {
  const r = rng(seed), n = points.length, pos = new Float32Array(n * 3), col = new Float32Array(n * 3), C = new THREE.Color(color);
  const q = points.map(() => [r() - 0.5, r(), r() - 0.5, r(), r() * 6.28]);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  const tex = canvasTex(64, 64, (x) => { const d = x.createRadialGradient(32, 32, 0, 32, 32, 32); d.addColorStop(0, '#fff'); d.addColorStop(0.35, 'rgba(255,255,255,.75)'); d.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = d; x.fillRect(0, 0, 64, 64); });
  const p = new THREE.Points(g, new THREE.PointsMaterial({ size, map: tex, vertexColors: true, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, toneMapped: false }));
  p.frustumCulled = false;
  p.update = t => {
    p.visible = t > 0;
    for (let i = 0; i < n; i++) {
      const [a, b, c, d, w] = q[i], tt = t - d * stagger, k = tt < 0 ? 0 : tt; const f = tt < 0 ? 0 : Math.max(0, 1 - tt / (life * (0.5 + b * 0.7)));
      pos[i * 3] = points[i].x + a * spread * k * 2 + Math.sin(w + k * 3) * 0.05 * k; pos[i * 3 + 1] = points[i].y + (0.3 + b) * rise * k; pos[i * 3 + 2] = points[i].z + c * spread * k * 2;
      col[i * 3] = C.r * f * 2; col[i * 3 + 1] = C.g * f * 2; col[i * 3 + 2] = C.b * f * 2;
    }
    g.attributes.position.needsUpdate = g.attributes.color.needsUpdate = true;
  };
  return p;
}
export function samplePoints(group, n, seed = 3) {
  group.updateMatrixWorld(true); const all = [], r = rng(seed);
  group.traverse(c => { if (c.isMesh) { const p = c.geometry.attributes.position; for (let i = 0; i < 260; i++) all.push(new THREE.Vector3().fromBufferAttribute(p, Math.floor(r() * p.count)).applyMatrix4(c.matrixWorld)); } });
  return Array.from({ length: n }, () => all[Math.floor(r() * all.length)]);
}

// ---------- goldfish: body about 1 long, swims towards +z ----------
let _fishT;
export function goldfish() {
  _fishT = _fishT || canvasTex(1024, 512, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, '#e8480c'); g.addColorStop(0.5, '#ff7d14'); g.addColorStop(0.78, '#ffb248'); g.addColorStop(1, '#ffe2a6'); x.fillStyle = g; x.fillRect(0, 0, w, h);
    x.lineWidth = 2.5;
    for (let j = 0; j < 20; j++) for (let i = 0; i < 42; i++) { const cx = i * 25 + (j % 2) * 12.5, cy = j * 26; x.strokeStyle = 'rgba(150,40,0,.42)'; x.beginPath(); x.arc(cx, cy, 16, 0.1, Math.PI - 0.1); x.stroke(); x.strokeStyle = 'rgba(255,235,180,.32)'; x.beginPath(); x.arc(cx, cy - 3, 14, 0.5, Math.PI - 0.5); x.stroke(); }
  });
  const g = new THREE.Group();
  const skin = new THREE.MeshPhysicalMaterial({ map: _fishT, roughness: 0.34, clearcoat: 0.7, clearcoatRoughness: 0.25 });
  const bg = new THREE.SphereGeometry(0.5, 72, 48); const p = bg.attributes.position;
  const prof = z => z > 0.2 ? Math.sqrt(Math.max(0, 1 - ((z - 0.2) / 0.303) ** 2)) ** 0.85 : lerp(0.2, 1, smooth((z + 0.52) / 0.72));
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), rr = Math.hypot(x, y) || 1e-6, k = prof(z); p.setXYZ(i, x / rr * k * 0.235, y / rr * k * (y > 0 ? 0.34 : 0.32), z); }
  bg.computeVertexNormals(); const base = p.array.slice(); const body = new THREE.Mesh(bg, skin); g.add(body);
  // fins
  const finM = new THREE.MeshPhysicalMaterial({ side: THREE.DoubleSide, transparent: true, opacity: 0.94, roughness: 0.45, clearcoat: 0.4, map: canvasTex(256, 256, (x) => { const d = x.createLinearGradient(0, 0, 256, 0); d.addColorStop(0, '#ff6d10'); d.addColorStop(0.6, '#ff9634'); d.addColorStop(1, '#ffd58c'); x.fillStyle = d; x.fillRect(0, 0, 256, 256); x.strokeStyle = 'rgba(170,45,0,.4)'; x.lineWidth = 3; for (let i = 0; i < 22; i++) { x.beginPath(); x.moveTo(0, 128 + (i - 11) * 4); x.lineTo(256, i * 12.2); x.stroke(); } }) });
  // fan fin: u outwards, v across; edge(v) length
  const fan = (L, a0, a1, scal = 0.1, root = 0.04) => { const G = new THREE.PlaneGeometry(1, 1, 18, 22), P = G.attributes.position; for (let i = 0; i < P.count; i++) { const u = P.getX(i) + 0.5, v = P.getY(i) + 0.5, a = lerp(a0, a1, v), l = L(v) * (1 + scal * Math.abs(Math.sin(v * 12)) * u); P.setXYZ(i, 0, (v - 0.5) * root + Math.sin(a) * l * u, -Math.cos(a) * l * u); } G.computeVertexNormals(); return new THREE.Mesh(G, finM); };
  const tail = new THREE.Group(); tail.position.z = -0.47; g.add(tail);
  const mkTail = s => { const m = fan(v => 0.62 - 0.26 * Math.exp(-(((v - 0.5) / 0.16) ** 2)), -0.95, 0.95, 0.08, 0.12); m.position.x = s * 0.02; m.rotation.y = s * 0.3; tail.add(m); return m; };
  const tails = [mkTail(1), mkTail(-1)];
  const dorsal = fan(v => 0.3 + 0.12 * v, 0.5, 1.75, 0.1, 0.02); { const P = dorsal.geometry.attributes.position; for (let i = 0; i < P.count; i++) P.setZ(i, P.getZ(i) * 1.1); } dorsal.position.set(0, 0.27, 0.0); g.add(dorsal);
  const anal = fan(() => 0.24, -1.2, -0.45); anal.position.set(0, -0.2, -0.24); g.add(anal);
  const pec = [1, -1].map(s => { const f = fan(() => 0.3, -0.7, 0.35); f.position.set(s * 0.21, -0.09, 0.18); g.add(f); return f; });
  // face
  const M = materials();
  for (const s of [1, -1]) { const e = new THREE.Group(); e.position.set(s * 0.185, 0.085, 0.335); e.rotation.y = s * 1.05; g.add(e); e.add(ball(0.085, M.eyeWhite, [0, 0, 0], [1, 1, 0.75])); e.add(ball(0.05, std(0x14100e, 0.15), [0, 0, 0.044], [1, 1, 0.5])); e.add(ball(0.014, std(0xffffff, 0.1, { emissive: 0xffffff, emissiveIntensity: 0.7 }), [0.018, 0.022, 0.068])); }
  const lip = mesh(new THREE.TorusGeometry(0.042, 0.02, 14, 32), std(0xff9a5c, 0.4), [0, -0.035, 0.5]); g.add(lip); const hole = ball(0.036, M.mouth, [0, -0.035, 0.492], [1, 1, 0.3]); g.add(hole);
  shadow(g);
  g.swim = (t, amp = 1) => {
    for (let i = 0; i < p.count; i++) { const z = base[i * 3 + 2], b = Math.max(0, 0.25 - z); p.setX(i, base[i * 3] + Math.sin(t * 5 + z * 4) * b * b * 0.16 * amp); }
    p.needsUpdate = true; tail.position.x = Math.sin(t * 5 - 1.9) * 0.08 * amp; tail.rotation.y = Math.sin(t * 5 - 2.6) * 0.4 * amp;
    tails.forEach((m, i) => { m.rotation.y = (i ? -1 : 1) * 0.3 + Math.sin(t * 5 - 3.2) * 0.22 * amp; }); pec.forEach((f, i) => { const s = i ? -1 : 1; f.rotation.set(0, -s * (0.75 + Math.sin(t * 4 + i) * 0.28), 0); });
    dorsal.rotation.z = Math.sin(t * 4) * 0.08; const o = 0.8 + 0.3 * Math.sin(t * 6); lip.scale.setScalar(o); hole.scale.set(o, o, 0.3);
  };
  g.swim(0); return g;
}

export function cloud(seed = 1, s = 1) {
  const r = rng(seed), g = new THREE.Group(), m = std(0xffffff, 1, { emissive: 0xbfd6f5, emissiveIntensity: 0.28 });
  for (let i = 0; i < 11; i++) { const a = (i / 10 - 0.5) * 2; g.add(ball(0.42 * (1 - Math.abs(a) * 0.5) * (0.8 + r() * 0.5), m, [a * 1.05, (r() - 0.25) * 0.28 * (1 - Math.abs(a)), (r() - 0.5) * 0.5], [1, 0.85, 1], 24)); }
  g.scale.setScalar(s); return g;
}

// ---------- bedroom (head end at -z, mattress top y=.55) ----------
export function bed() {
  const M = materials(), g = new THREE.Group(), white = std(0xf6f3ec, 0.9);
  g.add(rbox(1.36, 0.16, 2.2, 0.03, M.wood, [0, 0.28, 0]));
  g.add(rbox(1.3, 0.22, 2.1, 0.08, white, [0, 0.45, 0]));
  g.add(rbox(1.46, 1.05, 0.09, 0.06, M.wood, [0, 0.66, -1.12])); g.add(rbox(1.46, 0.5, 0.08, 0.05, M.wood, [0, 0.36, 1.13]));
  for (const x of [-0.66, 0.66]) for (const z of [-1.1, 1.1]) g.add(cyl(0.04, 0.032, 0.26, M.woodDark, [x, 0.13, z]));
  const pg = new THREE.SphereGeometry(0.5, 48, 32), p = pg.attributes.position; // pillow
  for (let i = 0; i < p.count; i++) { let x = p.getX(i) * 2, y = p.getY(i) * 2, z = p.getZ(i) * 2; const q = v => Math.sign(v) * Math.abs(v) ** 0.55; x = q(x); z = q(z); const dent = Math.exp(-((x / 0.4) ** 2 + (z / 0.6) ** 2)) * 0.35 * (y > 0 ? 1 : 0); p.setXYZ(i, x * 0.4, y * 0.12 * (1 - dent), z * 0.25); }
  pg.computeVertexNormals(); g.add(mesh(pg, white, [0, 0.65, -0.78]));
  return shadow(g);
}
// duvet from z0 (chest) to the foot, draped over a body lump
export function duvet(z0 = -0.28) {
  const W = 1.72, L = 1.02 - z0 + 0.1, G = new THREE.PlaneGeometry(W, L, 90, 90), P = G.attributes.position, uv = G.attributes.uv;
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i), z = z0 + (0.5 - P.getY(i) / L) * L; const legs = Math.exp(-(((Math.abs(x) - 0.1) / 0.13) ** 2)) * 0.15 + Math.exp(-((x / 0.2) ** 2)) * 0.08;
    const over = Math.max(0, Math.abs(x) - 0.66), X = Math.sign(x) * (Math.min(Math.abs(x), 0.66) + Math.min(over, 0.05)), roll = Math.exp(-(((z - z0) / 0.07) ** 2)) * 0.05;
    const wr = (n3(x * 5, z * 4, 2) - 0.5) * 0.05 + Math.sin(x * 14 + n3(x * 2, z * 3, 7) * 8) * 0.006;
    P.setXYZ(i, X, 0.6 + legs * (1 - 0.35 * smooth((z - 0.1) / 0.8)) * (1 - smooth((z - 0.8) / 0.22)) + roll + wr * (1 - 0.8 * smooth((z - 0.8) / 0.22)) - over * 1.9, z);
  }
  G.computeVertexNormals();
  const t = canvasTex(512, 512, (x) => { x.fillStyle = '#2f63b8'; x.fillRect(0, 0, 512, 512); x.fillStyle = '#ffd76a'; const r = rng(8); for (let i = 0; i < 26; i++) { const a = r() * 512, b = r() * 512, s = 7 + r() * 8; x.beginPath(); for (let k = 0; k < 10; k++) { const an = k * Math.PI / 5 - 1.57, q = k % 2 ? s * 0.45 : s; x.lineTo(a + Math.cos(an) * q, b + Math.sin(an) * q); } x.fill(); } });
  return shadow(new THREE.Mesh(G, std(0xffffff, 0.92, { map: t, side: THREE.DoubleSide })));
}
export function bedside() {
  const M = materials(), g = new THREE.Group(); g.add(rbox(0.42, 0.5, 0.4, 0.03, M.wood, [0, 0.3, 0])); g.add(rbox(0.34, 0.16, 0.02, 0.02, M.woodDark, [0, 0.4, 0.205])); g.add(ball(0.018, M.rivet, [0, 0.4, 0.225]));
  const c = new THREE.Group(); c.position.set(0, 0.67, 0.03); g.add(c); const red = std(0xd63a2f, 0.35);
  c.add(cyl(0.09, 0.09, 0.06, red, [0, 0, 0], [Math.PI / 2, 0, 0], 40)); c.add(cyl(0.077, 0.077, 0.063, std(0xfffaf0, 0.6), [0, 0, 0.001], [Math.PI / 2, 0, 0], 40)); const k = std(0x222222, 0.5);
  c.add(rbox(0.008, 0.05, 0.004, 0.003, k, [0.012, 0.018, 0.035], [0, 0, -0.6])); c.add(rbox(0.006, 0.066, 0.004, 0.003, k, [-0.014, 0.022, 0.035], [0, 0, 0.55]));
  for (const s of [-1, 1]) { c.add(ball(0.035, M.gun, [s * 0.05, 0.095, 0], [1, 0.8, 1])); c.add(cyl(0.009, 0.007, 0.05, red, [s * 0.055, -0.09, 0], [0, 0, s * 0.4])); }
  return shadow(g);
}

// ---------- breakfast ----------
export function breakfast() {
  const M = materials(), g = new THREE.Group(); g.add(rbox(1.3, 0.05, 0.75, 0.02, M.wood, [0, 0.76, 0])); for (const x of [-0.55, 0.55]) for (const z of [-0.28, 0.28]) g.add(cyl(0.03, 0.024, 0.74, M.woodDark, [x, 0.37, z]));
  const pts = [[0, 0], [0.05, 0], [0.055, 0.012], [0.1, 0.045], [0.125, 0.085], [0.118, 0.085], [0.09, 0.05], [0, 0.03]].map(a => new THREE.Vector2(...a));
  const bowl = mesh(new THREE.LatheGeometry(pts, 48), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.2, clearcoat: 1, side: THREE.DoubleSide }), [0, 0.787, 0.08]); g.add(bowl);
  g.add(cyl(0.113, 0.113, 0.004, std(0xfdfcf6, 0.25), [0, 0.862, 0.08], undefined, 40)); const r = rng(4), cols = [0xe8a33a, 0xd9803a, 0xf0c060];
  for (let i = 0; i < 26; i++) { const a = r() * 6.28, q = Math.sqrt(r()) * 0.09; g.add(mesh(new THREE.TorusGeometry(0.0145, 0.0062, 10, 20), std(cols[i % 3], 0.8), [Math.cos(a) * q, 0.867, 0.08 + Math.sin(a) * q], [Math.PI / 2 + (r() - 0.5) * 0.7, (r() - 0.5) * 0.7, 0])); }
  const jt = canvasTex(256, 384, (x) => { x.fillStyle = '#e23c30'; x.fillRect(0, 0, 256, 384); x.fillStyle = '#ffd24a'; x.beginPath(); x.arc(128, 210, 86, 0, 7); x.fill(); x.strokeStyle = '#c87a1a'; x.lineWidth = 15; for (const [a, b] of [[95, 190], [160, 180], [125, 240], [85, 235], [170, 235]]) { x.beginPath(); x.arc(a, b, 17, 0, 7); x.stroke(); } x.fillStyle = '#fff'; x.font = '800 54px Cap'; x.textAlign = 'center'; x.fillText('LOOPS', 128, 84); });
  const m = std(0xe23c30, 0.6), f = std(0xffffff, 0.6, { map: jt }); g.add(mesh(new THREE.BoxGeometry(0.21, 0.31, 0.075), [m, m, m, m, f, m], [-0.33, 0.94, -0.08], [0, 0.35, 0]));
  g.add(mesh(new THREE.CylinderGeometry(0.036, 0.03, 0.12, 32), new THREE.MeshPhysicalMaterial({ color: 0xff9a1f, roughness: 0.15, clearcoat: 1 }), [0.27, 0.845, 0.05]));
  return shadow(g);
}
export function spoon() { const M = materials(), g = new THREE.Group(); g.add(cyl(0.004, 0.006, 0.15, M.steelBright, [0, 0.075, 0])); g.add(ball(0.022, M.steelBright, [0, 0.168, 0], [0.8, 1.2, 0.35])); return shadow(g); }

// ---------- glass ----------
export function glassMat(color = 0x9fd4ff, power = 2.0, base = 0.1) {
  return new THREE.ShaderMaterial({ uniforms: { c: { value: new THREE.Color(color) }, a: { value: 1 } }, transparent: true, depthWrite: false, depthFunc: THREE.LessEqualDepth,
    vertexShader: 'varying vec3 n,v; void main(){ n=normalize(normalMatrix*normal); vec4 p=modelViewMatrix*vec4(position,1.); v=normalize(-p.xyz); gl_Position=projectionMatrix*p; }',
    fragmentShader: `uniform vec3 c; uniform float a; varying vec3 n,v; void main(){ float f=pow(1.-abs(dot(normalize(n),normalize(v))),${power.toFixed(1)}); vec3 h=normalize(vec3(-.4,.7,.6)); float s=pow(max(0.,dot(normalize(n),h)),60.)*.9; gl_FragColor=vec4(c*(.55+f*.9)+s, (${base.toFixed(2)}+f*.85+s)*a); }` });
}
// replace the material of a mesh by glass that shows no inner overlaps
export function toGlass(list, mat) {
  const dm = new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true });
  for (const c of list) { const d = new THREE.Mesh(c.geometry, dm); d.renderOrder = 20; c.add(d); c.material = mat; c.renderOrder = 21; c.castShadow = false; c.receiveShadow = false; }
}

// ---------- brain, front +z, about 1.9 long ----------
const brainR = d => { // direction -> radius
  const z = d.z, y = d.y, x = Math.abs(d.x); let r = 1 / Math.sqrt((d.x / 0.74) ** 2 + (y / (y > 0 ? 0.78 : 0.5)) ** 2 + (z / 0.98) ** 2);
  r *= 1 + 0.07 * Math.exp(-(((x - 0.6) / 0.25) ** 2 + ((y + 0.35) / 0.25) ** 2 + ((z - 0.2) / 0.4) ** 2)); return r;
};
export function brainGeo(half = false, detail = 60) {
  const G = new THREE.IcosahedronGeometry(1, detail), P = G.attributes.position, col = new Float32Array(P.count * 3), d = V(0, 0, 0), a = new THREE.Color(0xf2a7a0), b = new THREE.Color(0x9c3f48), c = new THREE.Color();
  for (let i = 0; i < P.count; i++) {
    d.fromBufferAttribute(P, i).normalize(); if (half && d.x > 0) { d.x = 0; d.normalize(); }
    const q = 3.1, wx = n3(d.x * q + 9, d.y * q, d.z * q) * 1.7, wy = n3(d.x * q, d.y * q + 5, d.z * q) * 1.7, wz = n3(d.x * q, d.y * q, d.z * q + 3) * 1.7;
    const v = n3(d.x * 4.2 + wx + 20, d.y * 4.2 + wy, d.z * 4.2 + wz) - 0.5, f = smooth(Math.abs(v) / 0.13), fis = half ? 1 : smooth(Math.abs(d.x) / 0.07);
    const r = brainR(d) * (0.925 + 0.075 * f) * (d.y > -0.3 ? lerp(0.86, 1, fis) : 1); P.setXYZ(i, d.x * r, d.y * r, d.z * r); c.copy(b).lerp(a, f * (0.35 + 0.65 * fis)); c.toArray(col, i * 3);
  }
  G.setAttribute('color', new THREE.BufferAttribute(col, 3)); G.computeVertexNormals();
  // smooth normals for a non-indexed sphere: average by position
  const m = new Map(), N = G.attributes.normal, key = i => `${P.getX(i).toFixed(4)},${P.getY(i).toFixed(4)},${P.getZ(i).toFixed(4)}`;
  for (let i = 0; i < P.count; i++) { const k = key(i), e = m.get(k) || [0, 0, 0]; e[0] += N.getX(i); e[1] += N.getY(i); e[2] += N.getZ(i); m.set(k, e); }
  for (let i = 0; i < P.count; i++) { const e = m.get(key(i)), l = Math.hypot(...e); l > 1e-5 ? N.setXYZ(i, e[0] / l, e[1] / l, e[2] / l) : N.setXYZ(i, 1, 0, 0); }
  return G;
}
const brainMat = () => new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.42, clearcoat: 0.45, clearcoatRoughness: 0.35, sheen: 0.4, sheenColor: new THREE.Color(0xffc0b8) });
function cerebellum(half) { const G = new THREE.SphereGeometry(0.34, 64, 90), P = G.attributes.position; for (let i = 0; i < P.count; i++) { let x = P.getX(i), y = P.getY(i), z = P.getZ(i); const k = 1 - 0.05 * Math.abs(Math.sin(y * 48)) ** 0.5; x *= 1.5 * k; if (half && x > 0) x = 0; P.setXYZ(i, x, y * 0.85 * k, z * k); } G.computeVertexNormals(); return mesh(G, new THREE.MeshPhysicalMaterial({ color: 0xd98582, roughness: 0.5, clearcoat: 0.3 }), [0, -0.53, -0.55]); }
const STEM = [V(0, -0.2, 0.02), V(0, -0.42, 0.0), V(0, -0.72, -0.08), V(0, -1.12, -0.2)];
export function brain() {
  const g = new THREE.Group(); g.add(new THREE.Mesh(brainGeo(), brainMat())); g.add(cerebellum(false));
  g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(STEM), 30, 0.13, 20), new THREE.MeshPhysicalMaterial({ color: 0xe9b0a0, roughness: 0.5, clearcoat: 0.3 }))); return shadow(g);
}
// left half with a painted midline section at x=0; look at it from +x (front of the brain on the left of frame)
export function halfBrain() {
  const g = new THREE.Group(); g.add(new THREE.Mesh(brainGeo(true, 60), brainMat())); g.add(cerebellum(true));
  const S = 420, W = 1024, H = 1024, X = z => 512 - z * S, Y = y => 470 - y * S;
  const t = canvasTex(W, H, x => {
    const path = (pts, close = true) => { x.beginPath(); const c = new THREE.CatmullRomCurve3(pts.map(p => V(p[0], p[1], 0)), close, 'catmullrom', 0.5).getPoints(160); c.forEach((p, i) => x[i ? 'lineTo' : 'moveTo'](X(p.x), Y(p.y))); if (close) x.closePath(); };
    const out = k => { const d = V(0, 0, 0); x.beginPath(); for (let i = 0; i <= 720; i++) { const a = i / 720 * Math.PI * 2; d.set(0, Math.sin(a), Math.cos(a)); const q = 3.1, wx = n3(9, d.y * q, d.z * q) * 1.7, wy = n3(0, d.y * q + 5, d.z * q) * 1.7, wz = n3(0, d.y * q, d.z * q + 3) * 1.7, v = n3(4.2 * 0 + wx + 20, d.y * 4.2 + wy, d.z * 4.2 + wz) - 0.5, f = smooth(Math.abs(v) / 0.13), r = brainR(d) * (0.925 + 0.075 * f) * k(f); x.lineTo(X(d.z * r), Y(d.y * r)); } x.closePath(); };
    out(() => 1.0); x.fillStyle = '#d4766f'; x.fill(); out(f => 0.93 - 0.09 * (1 - f)); x.fillStyle = '#f0a79a'; x.fill(); out(f => 0.8 - 0.14 * (1 - f)); x.fillStyle = '#f9cfbd'; x.fill();
    // medial folds
    x.lineCap = 'round'; x.strokeStyle = 'rgba(176,72,76,.75)'; x.lineWidth = 8;
    for (const f of [[[0.72, 0.1], [0.5, 0.42], [0.1, 0.54], [-0.35, 0.46], [-0.6, 0.22]], [[-0.6, 0.22], [-0.78, 0.3]], [[-0.5, 0.02], [-0.72, -0.02], [-0.88, -0.12]], [[0.3, 0.52], [0.36, 0.68]], [[-0.1, 0.53], [-0.14, 0.7]], [[0.62, 0.3], [0.78, 0.36]], [[0.7, -0.08], [0.88, 0.0]], [[-0.4, 0.42], [-0.48, 0.58]]]) { path(f, false); x.stroke(); }
    const sh = (pts, fill, line = '#b8605c', w = 5) => { path(pts); x.fillStyle = fill; x.fill(); x.strokeStyle = line; x.lineWidth = w; x.stroke(); };
    sh([[0.5, 0.02], [0.52, 0.18], [0.34, 0.32], [0, 0.36], [-0.34, 0.28], [-0.48, 0.1], [-0.42, 0.04], [-0.3, 0.17], [0, 0.24], [0.28, 0.21], [0.4, 0.12], [0.42, 0.0]], '#fff1e2'); // corpus callosum
    sh([[0.3, 0.12], [0.02, 0.2], [-0.24, 0.13], [-0.1, 0.05], [0.15, 0.02]], '#7d2c36', '#7d2c36', 2);   // ventricle
    sh([[0.18, 0.04], [0.04, 0.1], [-0.16, 0.05], [-0.18, -0.08], [0, -0.13], [0.16, -0.08]], '#e39a86');   // thalamus
    sh([[0.24, -0.1], [0.1, -0.14], [0.06, -0.26], [0.18, -0.3], [0.28, -0.2]], '#dd8874');                  // hypothalamus
    sh([[0.02, -0.14], [-0.17, -0.12], [-0.24, -0.3], [-0.28, -0.6], [-0.36, -1.14], [-0.14, -1.14], [-0.05, -0.8], [0.12, -0.62], [0.14, -0.42], [0.04, -0.3]], '#f6cdb4'); // stem with pons
    sh([[-0.3, -0.28], [-0.55, -0.24], [-0.82, -0.4], [-0.84, -0.66], [-0.6, -0.8], [-0.36, -0.72], [-0.3, -0.5]], '#d98582'); // cerebellum
    x.strokeStyle = '#fff1e2'; const tree = (a, b, an, L, w) => { if (L < 0.035) return; const c = a + Math.cos(an) * L, d = b + Math.sin(an) * L; x.lineWidth = w; x.beginPath(); x.moveTo(X(a), Y(b)); x.lineTo(X(c), Y(d)); x.stroke(); for (const q of [-0.62, 0, 0.62]) tree(c, d, an + q, L * 0.58, w * 0.62); }; tree(-0.33, -0.48, Math.PI, 0.17, 13);
  });
  const face = mesh(new THREE.PlaneGeometry(W / S, H / S), new THREE.MeshPhysicalMaterial({ map: t, transparent: true, alphaTest: 0.5, roughness: 0.45, clearcoat: 0.3 }), [0.012, (470 - 512) / S, 0], [0, Math.PI / 2, 0]); face.receiveShadow = true; g.add(face);
  g.traverse(c => { if (c.isMesh && c !== face) c.castShadow = true; }); g.LC = V(0.05, -0.46, -0.17); g.HC = V(0.05, -0.02, -0.33); return g;
}

// ---------- memory card: photo in a frame, facing +z, .6 wide ----------
const PICS = {
  cake(x) { x.fillStyle = '#ffd9e6'; x.fillRect(0, 0, 256, 256); x.fillStyle = '#fff'; x.fillRect(58, 130, 140, 80); x.fillStyle = '#ff6d8f'; x.fillRect(58, 118, 140, 26); for (let i = 0; i < 6; i++) { x.beginPath(); x.arc(70 + i * 23, 144, 12, 0, 7); x.fill(); } for (let i = 0; i < 3; i++) { x.fillStyle = '#4aa3ff'; x.fillRect(84 + i * 40, 78, 9, 40); x.fillStyle = '#ffb21e'; x.beginPath(); x.ellipse(88 + i * 40, 66, 8, 13, 0, 0, 7); x.fill(); } },
  beach(x) { x.fillStyle = '#7fd0ff'; x.fillRect(0, 0, 256, 256); x.fillStyle = '#ffdc54'; x.beginPath(); x.arc(190, 64, 32, 0, 7); x.fill(); x.fillStyle = '#1f8fd0'; x.fillRect(0, 128, 256, 50); x.fillStyle = '#f6dc9c'; x.fillRect(0, 172, 256, 90); x.strokeStyle = '#8a5a2b'; x.lineWidth = 13; x.beginPath(); x.moveTo(70, 200); x.quadraticCurveTo(62, 130, 90, 80); x.stroke(); x.strokeStyle = '#2f9e4a'; x.lineWidth = 15; x.lineCap = 'round'; for (const a of [-2.8, -2.2, -1.2, -0.4, 0.2]) { x.beginPath(); x.moveTo(90, 80); x.quadraticCurveTo(90 + Math.cos(a) * 36, 58 + Math.sin(a) * 26, 90 + Math.cos(a) * 62, 88 + Math.sin(a) * 26); x.stroke(); } },
  dog(x) { x.fillStyle = '#bfe8a8'; x.fillRect(0, 0, 256, 256); x.fillStyle = '#c98a4b'; x.beginPath(); x.ellipse(128, 138, 62, 66, 0, 0, 7); x.fill(); x.fillStyle = '#8a5528'; for (const s of [-1, 1]) { x.beginPath(); x.ellipse(128 + s * 62, 128, 20, 48, s * 0.25, 0, 7); x.fill(); } x.fillStyle = '#fbeedb'; x.beginPath(); x.ellipse(128, 166, 34, 28, 0, 0, 7); x.fill(); x.fillStyle = '#1e1512'; for (const s of [-1, 1]) { x.beginPath(); x.arc(128 + s * 25, 122, 9, 0, 7); x.fill(); } x.beginPath(); x.ellipse(128, 154, 13, 9, 0, 0, 7); x.fill(); x.fillStyle = '#ff7d8c'; x.beginPath(); x.ellipse(128, 188, 10, 16, 0, 0, 7); x.fill(); },
  fish(x) { const g = x.createLinearGradient(0, 0, 0, 256); g.addColorStop(0, '#4b3fae'); g.addColorStop(1, '#c49bff'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); x.fillStyle = 'rgba(255,255,255,.75)'; for (const [a, b, r] of [[50, 205, 28], [84, 212, 34], [190, 214, 32], [222, 208, 24]]) { x.beginPath(); x.arc(a, b, r, 0, 7); x.fill(); } x.fillStyle = '#ff7d14'; x.beginPath(); x.ellipse(116, 118, 60, 40, 0, 0, 7); x.fill(); x.beginPath(); x.moveTo(168, 118); x.quadraticCurveTo(210, 60, 228, 74); x.quadraticCurveTo(200, 118, 228, 164); x.quadraticCurveTo(205, 172, 168, 118); x.fill(); x.fillStyle = '#ffb248'; x.beginPath(); x.moveTo(90, 84); x.quadraticCurveTo(120, 40, 150, 90); x.fill(); x.fillStyle = '#fff'; x.beginPath(); x.arc(82, 108, 14, 0, 7); x.fill(); x.fillStyle = '#111'; x.beginPath(); x.arc(79, 108, 7, 0, 7); x.fill(); },
  maze(x) { x.fillStyle = '#efe3c6'; x.fillRect(0, 0, 256, 256); x.strokeStyle = '#4b5f8a'; x.lineWidth = 11; for (const p of [[30, 30, 226, 30], [226, 30, 226, 226], [226, 226, 30, 226], [30, 226, 30, 76], [76, 30, 76, 130], [76, 176, 180, 176], [122, 76, 122, 176], [122, 76, 180, 76], [180, 120, 180, 176]]) { x.beginPath(); x.moveTo(p[0], p[1]); x.lineTo(p[2], p[3]); x.stroke(); } x.fillStyle = '#ffc62e'; x.beginPath(); x.moveTo(132, 158); x.lineTo(172, 158); x.lineTo(172, 122); x.fill(); x.fillStyle = '#d99a10'; x.beginPath(); x.arc(160, 148, 5, 0, 7); x.fill(); },
};
export function card(kind) {
  const g = new THREE.Group(), fr = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.4, clearcoat: 0.5 }); g.add(rbox(0.62, 0.7, 0.05, 0.035, fr));
  g.add(mesh(new THREE.PlaneGeometry(0.5, 0.5), std(0xffffff, 0.55, { map: canvasTex(256, 256, PICS[kind]) }), [0, 0.05, 0.027])); shadow(g);
  g.save = k => { fr.color.set(0xffffff).lerp(new THREE.Color(0xffb52e), k); fr.metalness = 0.75 * k; fr.roughness = lerp(0.4, 0.25, k); fr.emissive.set(0xff9a10); fr.emissiveIntensity = 0.22 * k; }; return g;
}
// glowing beads that travel along curves
export function beads(curves, n, color, size = 0.035) {
  const m = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 14, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(2.2) }), n * curves.length), M4 = new THREE.Matrix4(), p = V(0, 0, 0), r = rng(12), off = Array.from({ length: n * curves.length }, () => [r(), r() - 0.5, r() - 0.5, 0.7 + r() * 0.6]); m.frustumCulled = false;
  // amount(phaseBornTime) in 0..1 sets how many are let out
  m.update = (t, speed, amount) => { curves.forEach((c, ci) => { for (let i = 0; i < n; i++) { const o = off[ci * n + i], ph = t * speed + (i + o[0] * 0.8) / n, u = ph - Math.floor(ph), born = t - u / speed, on = o[0] < amount(born) ? 1 : 0; c.getPoint(u, p); const s = size * o[3] * on * Math.sin(Math.min(1, u * 6) * 1.57) * Math.min(1, (1 - u) * 8); M4.makeScale(s, s, s).setPosition(p.x + o[1] * 0.07, p.y + o[2] * 0.07, p.z + o[2] * o[1] * 0.2); m.setMatrixAt(ci * n + i, M4); } }); m.instanceMatrix.needsUpdate = true; };
  return m;
}
export const tube = (c, r, mat, seg = 60) => new THREE.Mesh(new THREE.TubeGeometry(c, seg, r, 10), mat);

export function bin() {
  const g = new THREE.Group(), m = new THREE.MeshPhysicalMaterial({ color: 0x8d97a3, metalness: 0.9, roughness: 0.35, side: THREE.DoubleSide }); const b = new THREE.CylinderGeometry(0.15, 0.115, 0.34, 72, 1, true), p = b.attributes.position;
  for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + 0.02 * Math.sin(a * 24); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); } b.computeVertexNormals(); g.add(mesh(b, m, [0, 0.17, 0])); g.add(cyl(0.115, 0.115, 0.01, m, [0, 0.01, 0]));
  g.add(mesh(new THREE.TorusGeometry(0.153, 0.009, 10, 60), m, [0, 0.34, 0], [Math.PI / 2, 0, 0])); return shadow(g);
}
// movie camera looking along +z, on a tripod, lens height 1.25
export function movieCam() {
  const M = materials(), g = new THREE.Group(), dark = new THREE.MeshPhysicalMaterial({ color: 0x24262b, roughness: 0.42, clearcoat: 0.5 }), h = new THREE.Group(); h.position.y = 1.25; g.add(h);
  h.add(rbox(0.2, 0.26, 0.42, 0.03, dark)); h.add(cyl(0.07, 0.07, 0.16, M.gunDark, [0, 0.0, 0.28], [Math.PI / 2, 0, 0])); h.add(cyl(0.095, 0.08, 0.1, dark, [0, 0, 0.4], [Math.PI / 2, 0, 0])); h.add(cyl(0.07, 0.07, 0.01, new THREE.MeshPhysicalMaterial({ color: 0x27406e, roughness: 0.05, clearcoat: 1 }), [0, 0, 0.448], [Math.PI / 2, 0, 0]));
  const reels = [[0.27, 0.1], [0.27, -0.17]].map(([y, z]) => { const r = new THREE.Group(); r.position.set(0, y, z); h.add(r); r.add(cyl(0.13, 0.13, 0.07, dark, [0, 0, 0], [0, 0, Math.PI / 2], 48)); for (let i = 0; i < 5; i++) { const a = i * 1.2566; r.add(cyl(0.032, 0.032, 0.078, M.gun, [0, Math.cos(a) * 0.075, Math.sin(a) * 0.075], [0, 0, Math.PI / 2], 20)); } return r; });
  h.add(cyl(0.035, 0.028, 0.12, M.gunDark, [0.055, 0.06, -0.26], [Math.PI / 2, 0, 0])); g.lampM = new THREE.MeshStandardMaterial({ color: 0x4a2020, emissive: 0xff1010, emissiveIntensity: 0, roughness: 0.25 });
  h.add(cyl(0.032, 0.032, 0.02, M.gun, [-0.055, 0.075, -0.208], [Math.PI / 2, 0, 0])); h.add(ball(0.027, g.lampM, [-0.055, 0.075, -0.216]));
  const rec = mesh(new THREE.PlaneGeometry(0.13, 0.05), new THREE.MeshStandardMaterial({ map: canvasTex(256, 100, x => { x.fillStyle = '#24262b'; x.fillRect(0, 0, 256, 100); x.fillStyle = '#fff'; x.font = '800 76px Cap'; x.textAlign = 'center'; x.fillText('REC', 128, 78); }) }), [-0.005, -0.075, -0.2125], [0, Math.PI, 0]); h.add(rec);
  for (let i = 0; i < 3; i++) { const a = i * 2.094 + 0.5, A = V(0, 1.12, 0), B = V(Math.cos(a) * 0.42, 0, Math.sin(a) * 0.42), l = cyl(0.016, 0.02, 1, M.wood); l.position.copy(A).add(B).multiplyScalar(0.5); const d = A.clone().sub(B); l.scale.y = d.length(); l.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); g.add(l); }
  g.reels = reels; g.headG = h; return shadow(g);
}
// director's chair, sits towards +z, seat .62
export function chair() {
  const M = materials(), g = new THREE.Group(), cl = std(0x22314f, 0.9); for (const s of [-1, 1]) { g.add(rbox(0.035, 0.04, 0.5, 0.01, M.wood, [s * 0.29, 0.86, 0])); g.add(rbox(0.03, 0.04, 0.5, 0.01, M.wood, [s * 0.27, 0.6, 0])); for (const q of [-1, 1]) g.add(rbox(0.03, 0.3, 0.03, 0.008, M.wood, [s * 0.29, 0.72, q * 0.2])); g.add(rbox(0.03, 0.42, 0.03, 0.008, M.wood, [s * 0.29, 1.05, -0.24])); }
  for (const z of [-0.2, 0.2]) for (const s of [-1, 1]) g.add(rbox(0.03, 0.8, 0.03, 0.008, M.wood, [0, 0.3, z + s * 0.012], [0, 0, s * 0.75])); g.add(rbox(0.54, 0.02, 0.44, 0.008, cl, [0, 0.61, 0])); g.add(rbox(0.6, 0.2, 0.018, 0.008, cl, [0, 1.14, -0.245])); return shadow(g);
}

// ---------- mouse, nose +z, about .5 long, lies on y=0 ----------
export function mouse() {
  const g = new THREE.Group(), fur = new THREE.MeshPhysicalMaterial({ color: 0xb9a693, roughness: 0.85, sheen: 1, sheenColor: new THREE.Color(0xfff0e0), sheenRoughness: 0.6 }), pink = std(0xf0a3a0, 0.55), skin = [];
  const add = (m, glass = true) => { g.add(m); if (glass) skin.push(m); return m; };
  const G = new THREE.SphereGeometry(1, 64, 48), P = G.attributes.position; for (let i = 0; i < P.count; i++) { const z = P.getZ(i), k = z > 0 ? 1 - 0.18 * z * z : 1; P.setXYZ(i, P.getX(i) * 0.145 * k, (P.getY(i) * 0.15 * k) + 0.135, z * 0.23 - 0.06); } G.computeVertexNormals(); add(new THREE.Mesh(G, fur));
  const Hg = new THREE.SphereGeometry(1, 64, 48), Q = Hg.attributes.position; for (let i = 0; i < Q.count; i++) { const z = Q.getZ(i), k = z > 0 ? 1 - 0.62 * z ** 1.6 : 1; Q.setXYZ(i, Q.getX(i) * 0.105 * k, Q.getY(i) * 0.1 * k - Math.max(0, z) * 0.02, z * (z > 0 ? 0.17 : 0.11)); } Hg.computeVertexNormals(); const hd = add(mesh(Hg, fur, [0, 0.115, 0.17]));
  for (const s of [-1, 1]) { g.add(ball(0.068, fur, [s * 0.088, 0.215, 0.13], [1, 1, 0.22])); g.add(ball(0.052, pink, [s * 0.089, 0.215, 0.143], [1, 1, 0.12])); const l = mesh(new THREE.TorusGeometry(0.017, 0.0035, 8, 20, Math.PI), std(0x2c211c, 0.6), [s * 0.066, 0.128, 0.247], [0, s * 0.95, Math.PI]); g.add(l); g.add(ball(0.03, pink, [s * 0.07, 0.013, 0.17], [0.7, 0.4, 1.3])); for (let i = 0; i < 3; i++) g.add(cyl(0.0009, 0.0004, 0.13, std(0xffffff, 0.5), [s * 0.075, 0.088 + i * 0.011, 0.305], [0, s * 0.3, s * (1.35 + i * 0.2)], 6)); }
  g.add(ball(0.016, pink, [0, 0.1, 0.335])); g.add(tube(new THREE.CatmullRomCurve3([V(0, 0.05, -0.27), V(0.13, 0.02, -0.33), V(0.26, 0.018, -0.3), V(0.36, 0.018, -0.22), V(0.4, 0.02, -0.3)]), 0.0115, pink)); shadow(g); g.skin = skin; g.breathe = t => { const k = 1 + 0.025 * Math.sin(t * 2.6); skin[0].scale.set(k, k, 1); }; return g;
}

export function notebook() {
  const g = new THREE.Group(); g.add(rbox(0.36, 0.48, 0.02, 0.015, std(0x2b57a8, 0.6), [0, 0, -0.012])); const pg = mesh(new THREE.PlaneGeometry(0.335, 0.455), std(0xffffff, 0.9), [0, 0, 0.0005]);
  const c = document.createElement('canvas'); c.width = 768; c.height = 1043; const x = c.getContext('2d'), t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; pg.material.map = t; g.add(pg);
  for (let i = 0; i < 11; i++) g.add(mesh(new THREE.TorusGeometry(0.012, 0.0022, 8, 20), materials().steelBright, [-0.15 + i * 0.03, 0.228, 0.002], [0, Math.PI / 2, 0])); shadow(g);
  // strokes of the drawing, in page pixels
  const E = (cx, cy, rx, ry, a, b, n = 40) => Array.from({ length: n + 1 }, (_, i) => { const q = a + (b - a) * i / n; return [cx + Math.cos(q) * rx, cy + Math.sin(q) * ry]; }); const cur = pts => new THREE.CatmullRomCurve3(pts.map(p => V(p[0], p[1], 0))).getPoints(40).map(p => [p.x, p.y]);
  const S = [E(330, 560, 190, 128, 0.25, 6.03), cur([[515, 528], [590, 420], [665, 400], [640, 545], [670, 700], [590, 690], [512, 592]]), cur([[250, 442], [320, 350], [430, 380], [440, 455]]), E(232, 522, 26, 26, 0, 6.28, 20), E(238, 522, 9, 9, 0, 6.28, 10), cur([[150, 590], [172, 606], [196, 600]]), cur([[330, 600], [390, 640], [420, 590], [340, 572]]), E(120, 470, 16, 16, 0, 6.28, 14), E(90, 410, 11, 11, 0, 6.28, 12)];
  const len = S.map(s => s.slice(1).reduce((a, p, i) => a + Math.hypot(p[0] - s[i][0], p[1] - s[i][1]), 0)), tot = len.reduce((a, b) => a + b, 0);
  g.tip = V(0, 0, 0);
  g.draw = k => { x.fillStyle = '#fffdf4'; x.fillRect(0, 0, 768, 1043); x.strokeStyle = '#c4d9ee'; x.lineWidth = 2; for (let i = 0; i < 15; i++) { x.beginPath(); x.moveTo(0, 150 + i * 60); x.lineTo(768, 150 + i * 60); x.stroke(); } x.fillStyle = '#23324f'; x.font = '700 60px Cap'; x.fillText('MY DREAM', 70, 200); x.strokeStyle = '#e0631a'; x.lineWidth = 11; x.lineCap = x.lineJoin = 'round'; let left = clamp(k) * tot, last = S[0][0]; for (const [i, s] of S.entries()) { if (left <= 0) break; x.beginPath(); x.moveTo(...s[0]); for (let j = 1; j < s.length && left > 0; j++) { left -= Math.hypot(s[j][0] - s[j - 1][0], s[j][1] - s[j - 1][1]); x.lineTo(...s[j]); last = s[j]; } x.stroke(); } t.needsUpdate = true; g.tip.set((last[0] / 768 - 0.5) * 0.335, (0.5 - last[1] / 1043) * 0.455, 0.002); };
  g.draw(0); return g;
}
export function pencil() { const g = new THREE.Group(), y = std(0xffb81f, 0.45); g.add(cyl(0.0085, 0.0085, 0.2, y, [0, 0.13, 0], undefined, 6)); g.add(cyl(0.0085, 0.0015, 0.03, std(0xeccb9a, 0.8), [0, 0.016, 0])); g.add(cyl(0.0025, 0.0006, 0.008, std(0xe0631a), [0, 0.003, 0])); g.add(cyl(0.0088, 0.0088, 0.018, materials().steelBright, [0, 0.238, 0])); g.add(cyl(0.0082, 0.0082, 0.02, std(0xf08a90), [0, 0.256, 0])); return shadow(g); }
export function fishbowl() {
  const g = new THREE.Group(); const w = ball(0.158, new THREE.MeshPhysicalMaterial({ color: 0x9fdcff, transparent: true, opacity: 0.13, roughness: 0.05, depthWrite: false }), [0, 0.15, 0], [1, 0.86, 1], 48); w.renderOrder = 3; g.add(w);
  const sh = mesh(new THREE.SphereGeometry(0.172, 56, 40, 0, Math.PI * 2, 0.62, Math.PI - 0.62), glassMat(0xe8f6ff, 2.2, 0.06), [0, 0.158, 0]); sh.renderOrder = 5; g.add(sh); const rim = mesh(new THREE.TorusGeometry(0.1, 0.007, 10, 48), new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, transparent: true, opacity: 0.7, clearcoat: 1 }), [0, 0.298, 0], [Math.PI / 2, 0, 0]); g.add(rim);
  const r = rng(3); for (let i = 0; i < 60; i++) { const a = r() * 6.28, q = Math.sqrt(r()) * 0.085; g.add(ball(0.013, std([0x4a90e0, 0xf5f5f5, 0xffb84a][i % 3], 0.6), [Math.cos(a) * q, 0.03 + r() * 0.012, Math.sin(a) * q], [1, 0.8, 1], 10)); } return g;
}
export function saddle() {
  const M = materials(), g = new THREE.Group(), le = new THREE.MeshPhysicalMaterial({ color: 0x8a4a22, roughness: 0.4, clearcoat: 0.4, side: THREE.DoubleSide }); const G = new THREE.PlaneGeometry(1, 1, 40, 40), P = G.attributes.position; for (let i = 0; i < P.count; i++) { const u = P.getX(i) * 2, v = P.getY(i) * 2, a = u * 1.25; P.setXYZ(i, Math.sin(a) * 0.17, Math.cos(a) * 0.17 + 0.085 * v * v * (1 - u * u * 0.7) - 0.1, v * 0.23 * (1 - 0.25 * u * u)); } G.computeVertexNormals(); g.add(new THREE.Mesh(G, le));
  g.add(cyl(0.014, 0.02, 0.09, le, [0, 0.18, 0.21])); g.add(ball(0.026, le, [0, 0.235, 0.21])); for (const s of [-1, 1]) { g.add(rbox(0.03, 0.24, 0.008, 0.004, M.leather, [s * 0.172, -0.13, 0], [0, Math.PI / 2, 0])); g.add(mesh(new THREE.TorusGeometry(0.04, 0.008, 8, 24), M.gun, [s * 0.172, -0.28, 0], [0, Math.PI / 2, 0], [1, 1, 1])); } return shadow(g);
}
export function table(h = 0.8, r = 0.26) { const M = materials(), g = new THREE.Group(); g.add(cyl(r, r, 0.035, M.wood, [0, h - 0.018, 0], undefined, 48)); g.add(cyl(0.03, 0.03, h - 0.04, M.woodDark, [0, h / 2, 0])); g.add(cyl(0.05, 0.19, 0.04, M.woodDark, [0, 0.02, 0], undefined, 40)); return shadow(g); }
