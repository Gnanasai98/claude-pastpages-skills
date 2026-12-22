// Airflow around the ball, from wind-tunnel numbers (Mehta): where the air lets go on each side decides the push.
import * as T from './three.js';
export function airModel(kmh, seam, wear) { // angles are measured from the front of the ball
  const sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
  const vr = 142 - 34 * wear, flip = sm(vr - 4, vr + 6, kmh), trip = sm(38, 70, kmh) * sm(1.5, 11, Math.abs(seam)) * (1 - .5 * sm(26, 50, Math.abs(seam)));
  const seamSide = 82 + 31 * trip * (1 - flip) + 9 * flip, other = 82 + 33 * flip * trip, cs = (seamSide - other) / 30 * .27 * Math.sign(seam || 1);
  return { flip, trip, thS: seamSide, thO: other, cs, reverse: flip > .5 };
}
const COL = { a: new T.Color(.18, .75, 1.6), b: new T.Color(1.9, .62, .12) };
export function makeAir() {
  const NL = 26, LAY = [-.62, -.32, 0, .32, .62], NP = 150, N = NL * LAY.length, g = new T.BufferGeometry(), pos = new Float32Array(N * NP * 2 * 3), nx = new Float32Array(N * NP * 2 * 3), at = new Float32Array(N * NP * 2 * 4), idx = [];
  for (let l = 0; l < N; l++) for (let i = 0; i < NP - 1; i++) { const q = (l * NP + i) * 2; idx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); }
  g.setIndex(idx); g.setAttribute('position', new T.BufferAttribute(pos, 3)); g.setAttribute('nx', new T.BufferAttribute(nx, 3)); g.setAttribute('at', new T.BufferAttribute(at, 4));
  const u = { t: { value: 0 }, ca: { value: COL.a }, cb: { value: COL.b }, op: { value: 1 }, foc: { value: 0 } };
  const m = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide, uniforms: u,
    vertexShader: `attribute vec3 nx;attribute vec4 at;uniform float t;varying vec4 k;varying float e;
    float n1(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(fract(sin(i*12.99)*43758.5),fract(sin((i+1.)*12.99)*43758.5),f)*2.-1.;}
    void main(){k=at;e=position.y*0.+(length(nx)>0.?sign(nx.x+nx.z*.37+1e-5):1.);vec3 p=position;float tb=at.y;float s=at.x*2.1-t*3.4;
    vec3 w=vec3(n1(s+at.z*91.),n1(s*1.1+at.z*37.)*.8,n1(s*.9+at.z*53.)*.5)+.5*vec3(n1(s*2.0+at.z*11.),n1(s*2.1+at.z*7.),0.);p+=w*tb*.17;
    vec4 mv=modelViewMatrix*vec4(p,1.);vec3 vt=normalize((modelViewMatrix*vec4(nx,0.)).xyz);vec3 sd=normalize(cross(vt,normalize(mv.xyz)));mv.xyz+=sd*at.w*(.011+.008*tb);e=at.w;gl_Position=projectionMatrix*mv;}`,
    fragmentShader: `varying vec4 k;varying float e;uniform float t,op;uniform vec3 ca,cb;void main(){float b=1.-e*e;float s=k.x*.42-t*.62+k.z*7.;float d=fract(s);float pulse=smoothstep(0.,.75,d)*smoothstep(1.,.93,d);
    float fade=smoothstep(0.,.9,k.x)*smoothstep(9.6,6.8,k.x);vec3 c=mix(ca,cb,clamp(k.y*1.6,0.,1.));float a=b*fade*(.16+.95*pulse)*op;gl_FragColor=vec4(c*a*1.25,a);}` });
  const mesh = new T.Mesh(g, m); mesh.frustumCulled = false; const grp = new T.Group(); grp.add(mesh);
  // wake haze
  const WN = 900, wg = new T.BufferGeometry(), wp = new Float32Array(WN * 3), wr = new Float32Array(WN * 4); for (let i = 0; i < WN * 4; i++) wr[i] = Math.abs(Math.sin(i * 78.233 + 3.1) * 43758.5453) % 1; wg.setAttribute('position', new T.BufferAttribute(wp, 3)); wg.setAttribute('r', new T.BufferAttribute(wr, 4));
  const wu = { t: u.t, a: { value: new T.Vector4() }, d: { value: 0 }, op: u.op, sz: { value: 1 } }; const wm = new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: wu,
    vertexShader: `attribute vec4 r;uniform float t,d,sz;uniform vec4 a;varying float al;void main(){float s=fract(r.x+t*.16*(.7+r.w*.6));float z=mix(max(a.y,a.w)*.6,5.4,s);float zz=s;float lo=mix(a.x,-1.05-zz*.35,zz*.6),hi=mix(a.z,1.05+zz*.35,zz*.6);float x=mix(lo,hi,r.y)+d*z*.5;
    float sw=2.3+r.z*3.;x+=sin(t*sw+r.x*40.+z*2.2)*.16;z+=cos(t*sw*.9+r.y*40.)*.16;float y=(r.z-.5)*1.5+sin(t*2.+r.w*30.)*.12;al=smoothstep(0.,.12,s)*(1.-s)*(.35+.65*r.w);vec4 mv=modelViewMatrix*vec4(x,y,z,1.);gl_PointSize=sz*(18.+34.*r.w)/-mv.z;gl_Position=projectionMatrix*mv;}`,
    fragmentShader: 'uniform float op;varying float al;void main(){float r=length(gl_PointCoord-.5)*2.;float a=smoothstep(1.,0.,r);gl_FragColor=vec4(vec3(.62,.72,.95)*a*al*.2*op,1.);}' }); const wk = new T.Points(wg, wm); wk.frustumCulled = false; grp.add(wk);
  const A = { grp, u, wu, mesh, wake: wk }; let key = '';
  // sgn: which side the seam leans to (+1 = +x). Ball radius is 1 here; the air comes from -z.
  A.shape = (mod, sgn) => { const k = [mod.thS, mod.thO, mod.trip, mod.flip, sgn].map(x => x.toFixed(2)).join(); if (k === key) return; key = k; const D = Math.PI / 180, thP = (sgn > 0 ? mod.thS : mod.thO) * D, thN = (sgn > 0 ? mod.thO : mod.thS) * D, defl = -(thP - thN) * .62; wu.d.value = defl;
    wu.a.value.set(-Math.sin(thN), -Math.cos(thN), Math.sin(thP), -Math.cos(thP)); let q = 0; const seamA = 20 * D;
    LAY.forEach((y, li) => { const rr = Math.sqrt(1 - y * y); for (let l = 0; l < NL; l++) { const f = (l + .5) / NL * 2 - 1, side = Math.sign(f), n0 = side * (.03 + Math.pow(Math.abs(f), 1.75) * 2.1) * (rr * .4 + .6); let z = -4, x = n0, arc = 0, sep = null; const th = side > 0 ? thP : thN, isSeam = side === sgn, rnd = Math.abs(Math.sin((li * 31 + l) * 12.9898) * 43758.5) % 1; let px = [], turb = 0;
      const H = .064; for (let i = 0; i < NP; i++) { px.push([x, z, arc, turb]); let vx, vz; const X = x / rr, Z = z / rr, r2 = X * X + Z * Z, an = Math.atan2(Math.abs(X), -Z);
        if (!sep && an > th - .0) { const L = Math.hypot(...(A._v || [0, 1])); sep = { d: [...(A._v || [0, 1])], s: arc, x }; }
        if (!sep) { const r4 = r2 * r2; vz = 1 - (Z * Z - X * X) / r4; vx = -2 * Z * X / r4; const L = Math.hypot(vx, vz) || 1; vx /= L; vz /= L; A._v = [vx, vz]; const surf = Math.sqrt(r2); const near = Math.max(0, 1 - (surf - 1) / .5); const tr = isSeam ? (an > seamA + .25 ? mod.trip : 0) : (an > .9 ? mod.flip * mod.trip : 0); turb = Math.max(turb, Math.min(1, near * tr * (an - .3) * .55)); }
        else { const s = Math.min(1, (arc - sep.s) / 2.6), e = s * s * (3 - 2 * s), dx = Math.sin(defl) + side * .05, dz = Math.cos(defl); vx = sep.d[0] * (1 - e) + dx * e; vz = sep.d[1] * (1 - e) + dz * e; const L = Math.hypot(vx, vz); vx /= L; vz /= L; const nearW = Math.max(0, 1 - (Math.abs(sep.x) / rr - 1) / .55); turb += (Math.max(turb, nearW * .75 * Math.min(1, (arc - sep.s) / 1.4)) - turb) * .2; }
        x += vx * H; z += vz * H; arc += H; const rad = Math.hypot(x, z), lim = rr * 1.03; if (rad < lim) { x *= lim / rad; z *= lim / rad; } }
      for (let i = 0; i < NP; i++) { const a = px[Math.max(0, i - 1)], b = px[Math.min(NP - 1, i + 1)]; for (const s of [-1, 1]) { pos.set([px[i][0], y, px[i][1]], q * 3); nx.set([b[0] - a[0], 0, b[1] - a[1]], q * 3); at.set([px[i][2], px[i][3], rnd, s], q * 4); q++; } } } });
    for (const n of ['position', 'nx', 'at']) g.attributes[n].needsUpdate = true; };
  return A;
}
