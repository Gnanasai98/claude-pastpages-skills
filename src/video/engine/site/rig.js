// Joints that behave like a body: volume-keeping skin (dual quaternions), forearm, shoulder and hip twist spread along the limb,
// a collarbone that lifts with the arm, muscles that swell when a joint bends, and cloth that folds at elbows, knees, shoulders and hips.
import * as T from './three.js';
const V = (x, y, z) => new T.Vector3(x, y, z), Q = () => new T.Quaternion(), cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), sm = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };
export const RIG = { on: true, keep: .82 }; // keep: how much volume-keeping skin is used (0 = plain blending)
const C = T.ShaderChunk;
C.skinning_pars_vertex = C.skinning_pars_vertex.replace('return mat4( v1, v2, v3, v4 );', 'boneMus = vec3( v1.w, v2.w, v3.w ); v1.w = 0.; v2.w = 0.; v3.w = 0.; return mat4( v1, v2, v3, v4 );').replace('mat4 getBoneMatrix', `attribute vec4 mus; attribute vec4 mus2; varying vec4 vJ; vec3 boneMus;
	vec4 m2q( mat4 m ) { float a = m[0][0], b = m[1][1], c = m[2][2]; vec4 q; if ( a + b + c > 0. ) { float s = sqrt( a + b + c + 1. ) * 2.; q = vec4( ( m[1][2] - m[2][1] ) / s, ( m[2][0] - m[0][2] ) / s, ( m[0][1] - m[1][0] ) / s, .25 * s ); } else if ( a > b && a > c ) { float s = sqrt( 1. + a - b - c ) * 2.; q = vec4( .25 * s, ( m[1][0] + m[0][1] ) / s, ( m[2][0] + m[0][2] ) / s, ( m[1][2] - m[2][1] ) / s ); } else if ( b > c ) { float s = sqrt( 1. + b - a - c ) * 2.; q = vec4( ( m[1][0] + m[0][1] ) / s, .25 * s, ( m[2][1] + m[1][2] ) / s, ( m[2][0] - m[0][2] ) / s ); } else { float s = sqrt( 1. + c - a - b ) * 2.; q = vec4( ( m[2][0] + m[0][2] ) / s, ( m[2][1] + m[1][2] ) / s, .25 * s, ( m[0][1] - m[1][0] ) / s ); } return normalize( q ); }
	vec4 qm( vec4 a, vec4 b ) { return vec4( a.w * b.xyz + b.w * a.xyz + cross( a.xyz, b.xyz ), a.w * b.w - dot( a.xyz, b.xyz ) ); }
	vec3 qr( vec4 q, vec3 v ) { return v + 2. * cross( q.xyz, cross( q.xyz, v ) + q.w * v ); }
	mat4 getBoneMatrix`);
C.skinbase_vertex = `#ifdef USE_SKINNING
	mat4 boneMatX = getBoneMatrix( skinIndex.x ); vec3 bMus = boneMus * skinWeight.x;
	mat4 boneMatY = getBoneMatrix( skinIndex.y ); bMus += boneMus * skinWeight.y;
	mat4 boneMatZ = getBoneMatrix( skinIndex.z ); bMus += boneMus * skinWeight.z;
	mat4 boneMatW = getBoneMatrix( skinIndex.w ); bMus += boneMus * skinWeight.w;
	vec4 dr = vec4( 0. ), dd = vec4( 0. ), q0 = m2q( boneMatX );
	{ mat4 M[4]; M[0] = boneMatX; M[1] = boneMatY; M[2] = boneMatZ; M[3] = boneMatW; for ( int i = 0; i < 4; i ++ ) { float w = skinWeight[ i ]; if ( w > 0. ) { vec4 q = i == 0 ? q0 : m2q( M[ i ] ); if ( dot( q, q0 ) < 0. ) q = - q; dr += w * q; dd += w * .5 * qm( vec4( M[ i ][ 3 ].xyz, 0. ), q ); } } float l = length( dr ); dr /= l; dd /= l; }
	vec3 dqT = 2. * ( dr.w * dd.xyz - dd.w * dr.xyz + cross( dr.xyz, dd.xyz ) );
#endif`;
C.skinnormal_vertex = C.skinnormal_vertex.replace('objectNormal = vec4( skinMatrix * vec4( objectNormal, 0.0 ) ).xyz;', 'vec3 restN = objectNormal; objectNormal = mix( vec4( skinMatrix * vec4( objectNormal, 0.0 ) ).xyz, ( bindMatrixInverse * vec4( qr( dr, ( bindMatrix * vec4( objectNormal, 0. ) ).xyz ), 0. ) ).xyz, KEEP );'.replace('KEEP', RIG.keep.toFixed(2)));
C.skinning_vertex = `#ifdef USE_SKINNING
	vJ = vec4( mus.z, mus.w, bMus.y * mus2.x + bMus.z * mus2.y, 0. );
	vec4 skinVertex = bindMatrix * vec4( transformed, 1.0 ); skinVertex.xyz += normal * ( mus.x * bMus.x + mus.y * bMus.y );
	vec4 skinned = boneMatX * skinVertex * skinWeight.x + boneMatY * skinVertex * skinWeight.y + boneMatZ * skinVertex * skinWeight.z + boneMatW * skinVertex * skinWeight.w;
	skinned.xyz = mix( skinned.xyz, qr( dr, skinVertex.xyz ) + dqT, ${RIG.keep.toFixed(2)} );
	transformed = ( bindMatrixInverse * skinned ).xyz;
#endif`;
// cloth folds that appear only where a joint is bent
export function folds(m, amt = 1) { m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
	varying vec4 vJ; float foldH() { float a = vJ.y * 2.3; float h = sin( vJ.x * 205. + a ) * .55 + sin( vJ.x * 318. - a * 1.4 + 1. ) * .3 + sin( vJ.x * 128. + a * 2. + 2. ) * .4; return h * .0034 * ${amt.toFixed(2)} * clamp( vJ.z, 0., 1.4 ) * mix( .35, 1., smoothstep( .5, -.8, vJ.y ) ); }`).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
	{ float h = foldH(); vec3 sx = dFdx( - vViewPosition ), sy = dFdy( - vViewPosition ), r1 = cross( sy, normal ), r2 = cross( normal, sx ); float det = dot( sx, r1 ) * faceDirection; vec3 g = sign( det ) * ( dFdx( h ) * r1 + dFdy( h ) * r2 ); normal = normalize( abs( det ) * normal - g ); }`); }; m.customProgramCacheKey = () => 'folds' + amt; }
// ---- once per character file: extra twist bones, and where each muscle and joint sits on the mesh
export function augment(root) {
  root.updateMatrixWorld(true); const B = {}; let sk0 = null; const M = []; root.traverse(n => { if (n.isBone) B[n.name] = n; if (n.isSkinnedMesh) { M.push(n); sk0 ||= n.skeleton; } });
  const W0 = {}; for (const k in B) W0[k] = B[k].getWorldPosition(V(0, 0, 0)); const bones = [...sk0.bones], inv = [...sk0.boneInverses], ix = Object.fromEntries(bones.map((b, i) => [b.name, i]));
  for (const sd of ['L', 'R']) for (const [nw, old] of [['uptwist_', 'uparm_'], ['thtwist_', 'thigh_']]) { const b = new T.Bone(); b.name = nw + sd; b.position.copy(B[old + sd].position); B[old + sd].parent.add(b); ix[b.name] = bones.length; bones.push(b); inv.push(inv[ix[old + sd]].clone()); }
  const L = {}; for (const sd of ['L', 'R']) for (const [k, a, b, front, c] of [['ua', 'uparm_', 'loarm_', 1], ['la', 'loarm_', 'hand_', 1], ['th', 'thigh_', 'calf_', 1], ['ca', 'calf_', 'foot_', 1]]) { const A = W0[a + sd], E = W0[b + sd], u = E.clone().sub(A), len = u.length(); u.normalize(); const f = V(0, 0, 1); f.addScaledVector(u, -f.dot(u)).normalize(); L[k + sd] = { A, u, len, f }; }
  const own = {}; for (const sd of ['L', 'R']) { own[ix['uparm_' + sd]] = 'ua' + sd; own[ix['loarm_' + sd]] = 'la' + sd; own[ix['twist_' + sd]] = 'la' + sd; own[ix['thigh_' + sd]] = 'th' + sd; own[ix['calf_' + sd]] = 'ca' + sd; }
  const bell = (x, c, s) => Math.exp(-(((x - c) / s) ** 2)); const done = new Map();
  for (const m of M) { const g = m.geometry; if (!done.has(g)) { done.set(g, 1); const P = g.attributes.position, n = P.count, si = g.attributes.skinIndex, sw = g.attributes.skinWeight, I = new Uint16Array(n * 4), Wt = new Float32Array(n * 4), mu = new Float32Array(n * 4), m2 = new Float32Array(n * 4), p = V(0, 0, 0), r = V(0, 0, 0);
      for (let i = 0; i < n; i++) { p.fromBufferAttribute(P, i); const inf = []; const sh = {}; for (let k = 0; k < 4; k++) { const b = si.getComponent(i, k), w = sw.getComponent(i, k); if (w <= 0) continue; inf.push([b, w]); if (own[b]) sh[own[b]] = (sh[own[b]] || 0) + w; }
        const at = key => { const l = L[key], d = r.copy(p).sub(l.A), t = d.dot(l.u); const rr = d.addScaledVector(l.u, -t); return { t: t / l.len, d: t, side: rr.dot(l.f) / Math.max(rr.length(), 1e-4), len: l.len }; };
        for (const [full, tw] of [['uparm_', 'uptwist_'], ['thigh_', 'thtwist_']]) for (const sd of ['L', 'R']) { const q = inf.find(z => z[0] === ix[full + sd]); if (!q) continue; const a = at((full === 'uparm_' ? 'ua' : 'th') + sd), f = sm(full === 'uparm_' ? .02 : .0, full === 'uparm_' ? .8 : .75, a.t), w = q[1]; q[1] = w * f; if (f < 1) inf.push([ix[tw + sd], w * (1 - f)]); }
        inf.sort((a, b) => b[1] - a[1]); inf.length = Math.min(4, inf.length); const s = inf.reduce((a, b) => a + b[1], 0) || 1; inf.forEach(([b, w], k) => { I[i * 4 + k] = b; Wt[i * 4 + k] = w / s; });
        let best = null, bw = 0; for (const k in sh) if (sh[k] > bw) { bw = sh[k]; best = k; } if (!best) continue; const kd = best.slice(0, 2), a = at(best), fr = Math.max(0, a.side), bk = Math.max(0, -a.side); let mm = 0, cap = 0, S = 0, side = a.side, eE = 0, eS = 0;
        if (kd === 'ua') { mm = bell(a.t, .56, .2) * (.013 * fr + .005 * bk); const d = a.d - a.len; cap = .009 * bell(d, -.004, .04) * bk * bk; S = d; eE = bell(d, 0, .085); eS = bell(a.t, .1, .3); side = -a.side; }
        if (kd === 'la') { mm = .007 * bell(a.t, .25, .17); cap = .009 * bell(a.d, .004, .035) * bk * bk; S = a.d; eE = bell(a.d, 0, .08); side = -a.side; }
        if (kd === 'th') { mm = bell(a.t, .5, .25) * (.012 * fr + .006 * bk); const d = a.d - a.len; cap = .007 * bell(d, .0, .05) * fr * fr; S = d; eE = bell(d, 0, .1); eS = bell(a.t, .02, .22); }
        if (kd === 'ca') { mm = .012 * bell(a.t, .27, .16) * bk; cap = .007 * bell(a.d, .01, .045) * fr * fr; S = a.d; eE = bell(a.d, 0, .09); }
        const y = kd === 'ua' || kd === 'la' ? -side : side; /* +1 = outside of the bend for legs (front), inside for arms */ mu.set([mm * bw, cap * bw, S, kd === 'ua' || kd === 'la' ? -y : y], i * 4); m2.set([eE * bw, eS * bw, 0, 0], i * 4); }
      g.setAttribute('skinIndex', new T.Uint16BufferAttribute(I, 4)); g.setAttribute('skinWeight', new T.Float32BufferAttribute(Wt, 4)); g.setAttribute('mus', new T.Float32BufferAttribute(mu, 4)); g.setAttribute('mus2', new T.Float32BufferAttribute(m2, 4)); }
    m.bind(new T.Skeleton(bones, inv.map(q => q.clone())), m.bindMatrix.clone()); }
}
// ---- per player: called just before drawing
const ang = q => 2 * Math.acos(Math.min(1, Math.abs(q.w))); const swingTwist = (q, a) => { const d = q.x * a.x + q.y * a.y + q.z * a.z, t = new T.Quaternion(a.x * d, a.y * d, a.z * d, q.w); if (t.lengthSq() < 1e-9) t.identity(); t.normalize(); return [q.clone().multiply(t.clone().invert()), t]; };
export function rig(p) {
  const b = p.b, W = p.W0, ax = {}; for (const sd of ['L', 'R']) { ax['u' + sd] = W['loarm_' + sd].clone().sub(W['uparm_' + sd]).normalize(); ax['f' + sd] = W['hand_' + sd].clone().sub(W['loarm_' + sd]).normalize(); ax['t' + sd] = W['calf_' + sd].clone().sub(W['thigh_' + sd]).normalize(); }
  const act = p.act = {}; const upd = p.obj.updateMatrixWorld.bind(p.obj);
  const pose = () => { for (const sd of ['L', 'R']) { const h = swingTwist(b['hand_' + sd].quaternion, ax['f' + sd])[1], an = 2 * Math.atan2(h.x * ax['f' + sd].x + h.y * ax['f' + sd].y + h.z * ax['f' + sd].z, h.w); let a = an; if (a > Math.PI) a -= 2 * Math.PI; if (a < -Math.PI) a += 2 * Math.PI; b['twist_' + sd].quaternion.setFromAxisAngle(ax['f' + sd], a * .55); b['uptwist_' + sd].quaternion.copy(swingTwist(b['uparm_' + sd].quaternion, ax['u' + sd])[0]); b['thtwist_' + sd].quaternion.copy(swingTwist(b['thigh_' + sd].quaternion, ax['t' + sd])[0]);
      const el = ang(b['loarm_' + sd].quaternion), kn = ang(b['calf_' + sd].quaternion), grip = ang(b['f3-2_' + sd].quaternion), sho = ang(b['uptwist_' + sd].quaternion), hip = ang(b['thtwist_' + sd].quaternion), ank = Math.max(0, b['toe_' + sd].quaternion.x * -2);
      act['uparm_' + sd] = [sm(.2, 2.2, el), sm(.15, 1.7, el), sm(.5, 1.7, sho)]; act['uptwist_' + sd] = act['uparm_' + sd]; act['loarm_' + sd] = act['twist_' + sd] = [cl(grip * .55 + el * .2), sm(.15, 1.7, el), 0]; act['thigh_' + sd] = act['thtwist_' + sd] = [sm(.05, 1.3, kn), sm(.2, 1.6, kn), sm(.35, 1.4, hip)]; act['calf_' + sd] = [cl(.25 + ank + kn * .3), sm(.2, 1.6, kn), 0]; } };
  p.obj.updateMatrixWorld = f => { pose(); upd(f); };
  p.src.traverse(m => { if (!m.isSkinnedMesh) return; const s = m.skeleton, u = s.update.bind(s), ids = s.bones.map((q, i) => [i, q.name]).filter(q => /^(up|lo|twist|th|calf)/.test(q[1])); s.update = () => { u(); const a = s.boneMatrices; for (const [i, n] of ids) { const v = act[n]; if (v) { a[i * 16 + 3] = v[0]; a[i * 16 + 7] = v[1]; a[i * 16 + 11] = v[2]; } } }; });
}
// how far the collarbone lifts and swings for an arm pointing along d (player space, chest-relative)
export const clavicle = (d, s) => { const th = Math.acos(cl(-d.y, -1, 1)); return new T.Quaternion().setFromEuler(new T.Euler(0, s * -(d.z > 0 ? .34 : .28) * d.z * sm(.2, 1.2, th), s * sm(.45, 2.7, th) * .52, 'YZX')); };
export { swingTwist };
