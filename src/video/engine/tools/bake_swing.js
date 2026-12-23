// Solves the swing: bends the wanted path (WANT in the film's players.js) as little as possible until a real body can carry
// the bat along it with both hands fixed on the handle, and writes the result as swing.js. Takes a few minutes.
// node bake_swing.js <swing.js> [sweeps]   (FILM_URL and PP_BROWSER as in shoot.js)
const puppeteer = require('puppeteer-core'), fs = require('fs');
// Key times in seconds; 0 = bat meets ball, and must be one of them. Closer together where the bat is faster.
const TIMES = [-1.2, -.9, -.75, -.64, -.56, -.5, -.44, -.38, -.32, -.26, -.21, -.17, -.13, -.1, -.07, -.04, -.02, 0, .02, .04, .07, .1, .13, .17, .21, .26, .32, .4, .5, .6, .75, .9, 1.05, 1.2, 1.4, 1.7];

const inPage = async ({ TIMES, sweeps }) => {
  const T = await import('./three.js'), { carry, fit, strain } = await import('./grip.js'), { WANT } = await import('./players.js'), { clavicle } = await import('./rig.js');
  const b = F.pl.batter, D = Math.PI / 180, V = (...a) => new T.Vector3(...a), lerp = (a, c, k) => a + (c - a) * k, clamp = x => Math.min(1, Math.max(0, x)), N = TIMES.length, HIT = TIMES.indexOf(0);
  const PT = [V(0, .17, 0), V(0, -.75, 0), V(.35, -.3, 0)]; // three points on the bat: together they say where it is and how it is turned
  const want = TIMES.map(t => { const a = WANT.bat(t), d = V(a[3], a[4], a[5]).normalize(), f = V(a[6], a[7], a[8]); f.addScaledVector(d, -f.dot(d)).normalize(); const y = d.clone().negate(), q = new T.Quaternion().setFromRotationMatrix(new T.Matrix4().makeBasis(V().crossVectors(y, f).normalize(), y, f)), g = V(a[0], a[1], a[2]); return { g, q, hip: WANT.hip(t), chest: WANT.chest(t), pts: PT.map(v => v.clone().applyQuaternion(q).add(g)) }; });
  // what may change at each key time: bat position (3), bat turn (3), left and right elbow swing, chest turn, lean
  const step = [.004, .004, .004, .03, .03, .03, .04, .04, .02, .02], X = TIMES.map(() => step.map(() => 0));
  const turned = (i, x) => new T.Quaternion().setFromEuler(new T.Euler(x[3], x[4], x[5])).multiply(want[i].q), moved = (i, x) => want[i].g.clone().add(V(x[0], x[1], x[2]));
  const pose = (i, x) => { const { hip, chest } = want[i], M = { p: moved(i, x), q: turned(i, x) }; b.reset(); b.b.hips.position.set(...hip); b.spine(chest[1] * D, chest[0] * D + x[9], 0, chest[2] * D + x[8], [-.1, -.2, 1]); return { M, info: { L: carry(b, 'L', M, x[6], clavicle), R: carry(b, 'R', M, x[7], clavicle) } }; };
  const shift = (i, x) => { const q = turned(i, x), g = moved(i, x); return PT.map((v, k) => v.clone().applyQuaternion(q).add(g).sub(want[i].pts[k])); };
  const cost = (i, x, smooth) => {
    const t = TIMES[i], { M, info } = pose(i, x), k = clamp((t + .2) / .2), near = Math.max(0, 1 - Math.abs(t) / .05); // near = 1 at the hit
    const R = strain(b, info, M, t > -.3 && t < .03 ? { L: lerp(121, 151, k), R: lerp(56, 126, k) } : {}); // elbows on the way down: angles measured on batters
    for (let j = 0; j < 3; j++) R.push(x[j] / (.2 * (1 - near * .8)), x[j + 3] / ((t > .2 ? 26 : 55) * D * (1 - near * .92)));
    if (near > .9) { const at = (q, p) => V(0, -.46, .03).applyQuaternion(q).add(p), e = at(M.q, M.p).sub(at(want[i].q, want[i].g)); R.push(e.x / .006, e.y / .006, e.z / .006); } // the middle of the bat still meets the ball
    if (t < -.7 || Math.abs(t) < .1) { const toe = V(0, -.735, 0).applyQuaternion(M.q).add(M.p); R.push(Math.min(0, toe.y - .02) / .006); if (t < -.7) R.push(Math.max(0, toe.y - .07) / .02, (toe.z + .17) / .1, (toe.x + .34) / .1); } // toe above the ground, and by the back foot while he waits
    R.push(x[6] / 2.5, x[7] / 2.5, x[8] / .3, x[9] / .12); const cap = t < -.05 ? -.13 : -.02; for (const s of 'LR') R.push(Math.max(0, info[s].E.y - info[s].A.y - cap) / .03);
    if (smooth && i > 0 && i < N - 1) { // stay in line with the key times before and after
      const u = (TIMES[i] - TIMES[i - 1]) / (TIMES[i + 1] - TIMES[i - 1]), z = Math.max(.25, Math.min(1.5, (TIMES[i + 1] - TIMES[i - 1]) / .1)), a = X[i - 1], c = X[i + 1], A = shift(i - 1, a), C = shift(i + 1, c);
      shift(i, x).forEach((e, j) => { e.addScaledVector(A[j], u - 1).addScaledVector(C[j], -u); R.push(e.x / (.012 * z), e.y / (.012 * z), e.z / (.012 * z)); });
      for (const [j, s] of [[6, .1], [7, .1], [8, .03], [9, .03]]) R.push((x[j] - lerp(a[j], c[j], u)) / (s * z));
    } else if (smooth && i === 0) x.forEach((v, j) => R.push((v - X[1][j]) / (step[j] * 4)));
    return R;
  };
  const follow = (i, x, p, dt) => [...cost(i, x), ...[1.2, 1.2, 1.2, 6, 6, 6, 6, 6, 2, 2].map((s, j) => (x[j] - p[j]) / (s * dt + .02))];
  // work outwards from the hit, from several first guesses for the elbows, and keep the best
  let best = null; for (const l of [-70, 0, 70]) for (const r of [-70, 0, 70]) {
    X[HIT] = fit(x => cost(HIT, x), [0, 0, 0, 0, 0, 0, l * D, r * D, 0, 0], step, 30).x; for (const s of [-1, 1]) for (let i = HIT + s; i >= 0 && i < N; i += s) X[i] = fit(x => follow(i, x, X[i - s], Math.abs(TIMES[i] - TIMES[i - s])), X[i - s], step, 12).x;
    let c = 0; for (let k = 0; k < 4; k++) { c = 0; for (let i = 0; i < N; i++) { const f = fit(x => cost(i, x, true), X[i], step, 3); X[i] = f.x; c += f.c; } } if (!best || c < best.c) best = { c, X: X.map(v => [...v]) }; }
  best.X.forEach((v, i) => X[i] = v); let total = 0; for (let k = 0; k < sweeps; k++) { total = 0; for (let q = 0; q < N; q++) { const i = k % 2 ? N - 1 - q : q, f = fit(x => cost(i, x, true), X[i], step, 4); X[i] = f.x; total += f.c; } }
  const r = (v, n = 3) => +v.toFixed(n), out = { BAT: [], CHEST: [], ELBOW: [] };
  TIMES.forEach((t, i) => { const x = X[i], { M } = pose(i, x), dir = (y, z) => V(0, y, z).applyQuaternion(M.q).toArray(), c = want[i].chest; out.BAT.push([t, ...[...M.p.toArray(), ...dir(-1, 0), ...dir(0, 1)].map(v => r(v))]); out.CHEST.push([t, r(c[0] + x[9] / D, 1), r(c[1], 1), r(c[2] + x[8] / D, 1)]); out.ELBOW.push([t, r(x[6]), r(x[7])]); });
  return { out, total };
};

(async () => {
  const [file, sweeps = 30] = process.argv.slice(2), br = await puppeteer.launch({ executablePath: process.env.PP_BROWSER || '/usr/bin/google-chrome', headless: 'new', protocolTimeout: 3600000, args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await br.newPage(); p.on('pageerror', e => console.log('PERR', e.message.slice(0, 500))); await p.goto((process.env.FILM_URL || 'http://127.0.0.1:8770/') + 'render.html'); await p.waitForFunction('window.ok', { timeout: 120000 });
  const { out, total } = await p.evaluate(inPage, { TIMES, sweeps: +sweeps }), rows = a => '[' + [[-9, ...a[0].slice(1)], ...a].map(r => '[' + r.join(', ') + ']').join(', ') + ']';
  fs.writeFileSync(file, '// Solved by tools/bake_swing.js: the bat, chest and elbows of one swing that a fixed two-hand grip can really carry. Time 0 = bat meets ball.\n' + Object.entries(out).map(([k, a]) => `export const ${k} = ${rows(a)};\n`).join('')); console.log('strain', total.toFixed(0)); await br.close();
})();
