// The movement check: poses every frame of every shot without drawing it, and measures each person against what a real body can do.
// node moves.js <out.json> [fps] [shot,shot]   (FILM_URL and PP_BROWSER as in shoot.js)
const puppeteer = require('puppeteer-core'), fs = require('fs');
// Largest value allowed, except where the name says min. Lengths in cm, angles in degrees.
const LIM = { off: 2, wrapMin: 3, gapMin: -1.5, gap: 5, stump: .5, slide: 2, turn: 25, vee: 50, vees: 40, row: 40, wrist: 75, twist: 95, elbowMin: 28, headMin: 0, foot: 1.5, sink: 1, jerk: 1.8, neck: 95 };

const inPage = ({ ids, fps, LIM }) => {
  const DEG = 180 / Math.PI, V0 = F.cam.position.constructor, V = (x = 0, y = 0, z = 0) => new V0(x, y, z), wrap = a => ((a + 540) % 360 + 360) % 360 - 180;
  const seg = (q, a, b) => { const u = b.clone().sub(a), t = Math.max(0, Math.min(1, q.clone().sub(a).dot(u) / Math.max(1e-9, u.lengthSq()))); return q.distanceTo(a.clone().addScaledVector(u, t)); };
  const split = (q, a) => { const d = q.x * a.x + q.y * a.y + q.z * a.z, l = Math.hypot(d, q.w) || 1, t = q.clone(); t.set(a.x * d / l, a.y * d / l, a.z * d / l, q.w / l); const s = q.clone().multiply(t.invert()); return [2 * Math.acos(Math.min(1, Math.abs(s.w))) * DEG, wrap(2 * Math.atan2(d / l, q.w / l) * DEG)]; }; // [bend, twist]
  const JOINTS = ['hips', 'chest', 'head', 'uparm_L', 'uparm_R', 'loarm_L', 'loarm_R', 'hand_L', 'hand_R', 'thigh_L', 'thigh_R', 'calf_L', 'calf_R'];
  // everything about one person in one frame; k = how many times normal size he is, so all limits are in his own scale
  const measure = p => {
    p.obj.updateMatrixWorld(true); const k = p.obj.scale.x, B = p.bat, m = { bat: !!B && B.visible }, at = n => p.b[n].getWorldPosition(V());
    for (const s of 'LR') {
      const h = m[s] = {}, S = at('uparm_' + s), E = at('loarm_' + s), H = at('hand_' + s), head = p.b.head.localToWorld(V(0, .09, .015)), rest = p.W0['hand_' + s].clone().sub(p.W0['loarm_' + s]).normalize();
      [h.wrist, h.twist] = split(p.b['hand_' + s].quaternion, rest); h.twist = Math.abs(h.twist); h.elbow = 180 - E.clone().sub(S).angleTo(H.clone().sub(E)) * DEG; h.head = (Math.min(seg(head, E, H), seg(head, S, E)) / k - .155) * 100;
      const f = at('foot_' + s), t = at('toe_' + s); h.foot = [f.x / k, f.z / k]; h.low = Math.min(f.y / k - p.W0['foot_' + s].y, t.y / k - p.W0['toe_' + s].y) * 100; h.high = Math.max(f.y / k - p.W0['foot_' + s].y, t.y / k - p.W0['toe_' + s].y) * 100;
      if (!m.bat) continue;
      // the hand in the bat's own space: 0 degrees is the back ridge
      const inv = B.matrixWorld.clone().invert(), L = n => at(n).applyMatrix4(inv), rad = q => Math.hypot(q.x, q.z + .002), ang = q => Math.atan2(q.x, -(q.z + .002)) * DEG, j = i => [2, 3, 4, 5].map(f => L(`f${f}-${i}_${s}`)), k1 = j(1), k2 = j(2), k3 = j(3);
      const fist = p.handPoint(s, .86, .0322).applyMatrix4(inv); h.off = rad(fist) * 100; h.along = -fist.y * 100; h.turn = ang(k1[0].clone().add(k1[3]).multiplyScalar(.5)); h.vee = ang(L('f1-2_' + s).add(k1[0]).multiplyScalar(.5)); h.row = V(0, -1, 0).angleTo(k1[0].clone().sub(k1[3])) * DEG;
      h.wrap = k1.filter((q, i) => { const tip = k3[i].clone().multiplyScalar(1.85).addScaledVector(k2[i], -.85); return Math.abs(wrap(ang(k2[i]) - ang(q)) + wrap(ang(tip) - ang(k2[i]))) > 100 && Math.max(rad(k2[i]), rad(k3[i])) < .062; }).length;
    }
    if (m.bat) { let deep = 0; for (const x of [-.054, 0, .054]) for (let y = -.76; y < .04; y += .02) { const q = B.localToWorld(V(y < -.22 ? x : 0, y, 0)); for (const sx of [-.114, 0, .114]) if (q.y < .74) deep = Math.max(deep, .034 - Math.hypot(q.x - sx, q.z)); } m.stump = deep * 100; } // the batting stumps
    const face = n => V(0, 0, 1).applyQuaternion(p.b[n].getWorldQuaternion(p.b[n].quaternion.clone())); m.neck = face('head').angleTo(face('chest')) * DEG;
    m.q = Object.fromEntries(JOINTS.map(n => [n, p.b[n].quaternion.clone()])); return m;
  };
  const judge = (p, M) => {
    const g = {}, put = (name, v, lim, u, min) => { const e = g[name] ||= { worst: v, lim, bad: 0, n: 0, at: u }; e.n++; if (min ? v < lim : v > lim) e.bad++; if (min ? v < e.worst : v > e.worst) { e.worst = v; e.at = u; } };
    const has = M.filter(m => m.bat), one = has.length && has.filter(m => m.L.off > 15).length * 2 > has.length, side = { L: 'left', R: 'right' }; // one = he holds the bat in his right hand only
    for (const s of one ? 'R' : 'LR') {
      if (!has.length) break; const N = ', ' + (s === 'L' ? 'top hand' : 'bottom hand'), al = has.map(m => m[s].along).sort((a, b) => a - b)[has.length >> 1], sum = f => has.reduce((a, m) => a + f(m[s].turn / DEG), 0), mean = Math.atan2(sum(Math.sin), sum(Math.cos)) * DEG;
      for (const m of has) { const h = m[s]; put('off the handle' + N, h.off, LIM.off, m.u); put('fingers round the handle' + N, h.wrap, LIM.wrapMin, m.u, true); put('knuckles in line with the handle' + N, h.row, LIM.row, m.u); put('slides along the handle' + N, Math.abs(h.along - al), LIM.slide, m.u); put('turns round the handle' + N, Math.abs(wrap(h.turn - mean)), LIM.turn, m.u); if (!one) put('V down the back of the bat' + N, Math.abs(h.vee), LIM.vee, m.u); }
    }
    for (const m of has) { if (!one) { const gap = m.R.along - m.L.along - 8.6; put('two Vs in line', Math.abs(wrap(m.L.vee - m.R.vee)), LIM.vees, m.u); put('gap between the hands', gap, LIM.gap, m.u); put('hands overlap', gap, LIM.gapMin, m.u, true); } if (p.obj.scale.x < 1.5 && !p.noStumps) put('bat through the stumps', m.stump, LIM.stump, m.u); }
    for (const m of M) put('head turned too far', m.neck, LIM.neck, m.u);
    for (const m of M) for (const s of 'LR') { const h = m[s], N = ', ' + side[s]; put('wrist bend' + N, h.wrist, LIM.wrist, m.u); put('forearm twist' + N, h.twist, LIM.twist, m.u); put('elbow folded too far' + N, h.elbow, LIM.elbowMin, m.u, true); put('arm through the head' + N, h.head, LIM.headMin, m.u, true); put('foot under the ground' + N, -h.low, LIM.sink, m.u); }
    for (let i = 1; i < M.length; i++) for (const s of 'LR') { const a = M[i - 1][s], b = M[i][s]; if (Math.max(a.high, b.high) < .8) put('planted foot slides, ' + side[s], Math.hypot(a.foot[0] - b.foot[0], a.foot[1] - b.foot[1]) * 100, LIM.foot, M[i].u); }
    // a jerk: a joint whose speed jumps and falls back within a frame, far above the frames beside it
    for (const n of JOINTS) { const v = M.slice(1).map((m, i) => m.q[n].angleTo(M[i].q[n]) * DEG); for (let i = 1; i < v.length - 1; i++) put('jerk, ' + n.replace('_', ' '), v[i] > 4 ? v[i] / (Math.max(v[i - 1], v[i + 1]) + 3) : 0, LIM.jerk, M[i + 1].u); }
    return Object.fromEntries(Object.entries(g).filter(([, e]) => e.bad).map(([k, e]) => [k, { ...e, worst: +e.worst.toFixed(1), at: +e.at.toFixed(2) }]));
  };
  const real = F.R.render, res = []; F.R.render = () => {}; const men = Object.entries(F.pl || {}).filter(([, p]) => p.b?.hips && p.W0);
  for (const S of F.tl().S) { if (ids && !ids.includes(S.id)) continue; const got = {}, n = Math.floor(S.d * fps); for (let i = 0; i < n; i++) { const u = (i + .5) / fps; F.draw(S.t + u, 1); for (const [k, p] of men) if (p.obj.visible) (got[k] ||= []).push({ ...measure(p), u }); }
    res.push({ shot: S.id, people: Object.fromEntries(Object.entries(got).filter(([, M]) => M.length > 2).map(([k, M]) => [k, judge(F.pl[k], M)])) }); }
  F.R.render = real; return res;
};

(async () => {
  const [out, fps = 30, ids] = process.argv.slice(2), br = await puppeteer.launch({ executablePath: process.env.PP_BROWSER || '/usr/bin/google-chrome', headless: 'new', protocolTimeout: 900000, args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); p.on('pageerror', e => console.log('PERR', e.message.slice(0, 500))); await p.goto((process.env.FILM_URL || 'http://127.0.0.1:8770/') + 'render.html'); await p.waitForFunction('window.ok', { timeout: 120000 });
  fs.writeFileSync(out, JSON.stringify(await p.evaluate(inPage, { ids: ids?.split(','), fps: +fps, LIM }), null, 1)); await br.close();
})();
