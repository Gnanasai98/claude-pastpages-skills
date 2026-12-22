// One delivery, solved with Rapier at 960 steps a second in real units. The swing push comes from the airflow model.
import { airModel } from './air.js';
import { BR } from './ball.js';
import { PITCH } from './world.js';
let RP = null; export async function loadPhys() { const m = await import('./rapier.js'); await m.init(); RP = m; }
const HZ = 960, OUT = 240, K = .5 * 1.2 * Math.PI * BR * BR / .156;
function run(p, r0, vx, vy, full) {
  const v0 = p.kmh / 3.6, w = new RP.World({ x: 0, y: -9.81, z: 0 }); w.timestep = 1 / HZ; w.integrationParameters.lengthUnit = .25; const m = airModel(p.kmh, p.seam, p.wear);
  w.createCollider(RP.ColliderDesc.cuboid(60, .5, 60).setTranslation(0, -.5, 0).setFriction(.32).setRestitution(.52)); const ST = [], BL = [];
  if (full) { for (let i = -1; i < 2; i++) { const b = w.createRigidBody(RP.RigidBodyDesc.dynamic().setTranslation(i * .0965, .3555 + .0005, 0).setAngularDamping(.4).setCcdEnabled(true)); w.createCollider(RP.ColliderDesc.cylinder(.354, .0178).setDensity(720).setFriction(.8).setRestitution(.2), b); ST.push(b); } for (const i of [-1, 1]) { const q = { x: 0, y: 0, z: Math.SQRT1_2, w: Math.SQRT1_2 }, b = w.createRigidBody(RP.RigidBodyDesc.dynamic().setTranslation(i * .0485, .7205, 0).setRotation(q).setCcdEnabled(true).setAngularDamping(.15)); w.createCollider(RP.ColliderDesc.cylinder(.046, .0082).setDensity(700).setRestitution(.35), b); BL.push(b); } }
  const ball = w.createRigidBody(RP.RigidBodyDesc.dynamic().setTranslation(r0.x, r0.y, r0.z).lockRotations()); w.createCollider(RP.ColliderDesc.ball(BR).setDensity(.156 / (4 / 3 * Math.PI * BR ** 3)).setRestitution(.55).setFriction(.3), ball);
  const vz = -Math.sqrt(Math.max(1, v0 * v0 - vx * vx - vy * vy)); ball.setLinvel({ x: vx, y: vy, z: vz }, true);
  const T = full ? p.tail || 3.2 : 1.6, n = Math.ceil(T * HZ), pos = [], st = [], bl = []; let bounce = null, hit = null, xs = null, ys = null, side = 0, pv = vy, swing = 0, sv = 0;
  for (let i = 0; i <= n; i++) {
    const c = ball.translation(), v = ball.linvel(), t = i / HZ;
    if (i % (HZ / OUT) === 0) { pos.push(c.x, c.y, c.z); if (full) { for (const b of ST) { const a = b.translation(), q = b.rotation(); st.push(a.x, a.y, a.z, q.x, q.y, q.z, q.w); } for (const b of BL) { const a = b.translation(), q = b.rotation(); bl.push(a.x, a.y, a.z, q.x, q.y, q.z, q.w); } } }
    if (bounce == null && pv < -.5 && v.y > pv + 1) bounce = { t, x: c.x, z: c.z }; pv = v.y;
    if (hit == null && c.z <= .06) { hit = { t, x: c.x, y: c.y }; if (!full) break; }
    if (c.z > .3 && hit == null) { const s = Math.hypot(v.x, v.y, v.z), a = bounce ? 0 : K * s * s * m.cs * p.swing, d = K * s * .42; sv += a / HZ; swing += sv / HZ; ball.setLinvel({ x: v.x + (a - d * v.x) / HZ, y: v.y - d * v.y / HZ, z: v.z - d * v.z / HZ }, true); }
    w.step();
  }
  w.free(); return { pos: new Float32Array(pos), st, bl, bounce, hit: hit || { t: 1.6, x: 0, y: 0 }, swing: Math.abs(swing), n: pos.length / 3, m, v0, r0, vx, vz };
}
const cache = {};
export function delivery(p, r0) { // solves the bowler's aim so the ball finishes where it was meant to
  const key = JSON.stringify([p.kmh, p.seam, p.wear, p.swing, p.aim, p.len, r0].map(x => typeof x === 'number' ? +x.toFixed(4) : x)); if (cache[key]) return cache[key];
  let vx = 0, vy = -1.5, d; const v0 = p.kmh / 3.6; for (let k = 0; k < 7; k++) { d = run(p, r0, vx, vy, false); const zb = d.bounce ? d.bounce.z : -1; const dist = r0.z - p.len; const T = dist / (v0 * .955); if (k === 0) vy = -(r0.y - BR) / T + 4.905 * T; else vy += (p.len - zb) * -1.0 * .5 * v0 * .25 / 7 * (d.bounce ? 1 : -1); vx += (p.aim - d.hit.x) / Math.max(.3, d.hit.t) * .96; vy = Math.max(-9, Math.min(3, vy)); }
  d = run(p, r0, vx, vy, true); d.key = key; d.at = (t, a = [0, 0, 0]) => { const f = Math.min(d.n - 1.001, Math.max(0, t * OUT)), i = Math.floor(f), u = f - i; for (let k = 0; k < 3; k++) a[k] = d.pos[i * 3 + k] * (1 - u) + d.pos[i * 3 + 3 + k] * u; if (t < 0) { a[0] += vx * t; a[1] += vy * t; a[2] += d.vz * t; } return a; };
  d.set = (t, W) => { const i = Math.max(0, Math.min(d.n - 1, Math.round(t * OUT))); W.s.forEach((m, k) => { const o = (i * 3 + k) * 7; m.position.fromArray(d.st, o); m.quaternion.fromArray(d.st, o + 3); }); W.b.forEach((m, k) => { const o = (i * 2 + k) * 7; m.position.fromArray(d.bl, o); m.position.y -= .0045 * Math.max(0, 1 - t); m.quaternion.fromArray(d.bl, o + 3); }); };
  return cache[key] = d;
}
