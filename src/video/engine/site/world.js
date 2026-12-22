// The ground: sky, light, stadium, crowd, grass, pitch, stumps. Units are metres.
// Batting stumps stand at z = 0, the bowler's stumps at z = 20.12. +x is the leg side for the right-hander.
import { BRAND } from './brand.js';
import * as T from './three.js';
export const PITCH = 20.12, CREASE = 1.22;
export const rng = s => () => ((s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x6D2B79F5 | 0, ((s ^ (s >>> 13)) >>> 0) / 4294967296));
export function canvasTex(w, h, draw, { srgb = true, repeat = null, aniso = 8 } = {}) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new T.CanvasTexture(c); if (srgb) t.colorSpace = T.SRGBColorSpace; t.anisotropy = aniso;
  if (repeat) { t.wrapS = t.wrapT = T.RepeatWrapping; t.repeat.set(...repeat); } return t;
}
const NOISE = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}`;
// Looks: every sky the editor can pick
export const SKIES = {
  golden: { top: 0x2f6fb5, mid: 0x9cc7e6, low: 0xffdcae, sun: 0xffd9a0, sunI: 4.3, sky: 0xa9c9ee, skyI: 1.25, az: 2.15, el: .46, cloud: .75, exp: 1.16, fog: 0xb9cfe0, env: .55, warm: .03 },
  noon: { top: 0x1f62b8, mid: 0x74b3e8, low: 0xd7ecf7, sun: 0xfff3df, sunI: 4.4, sky: 0xbcd9ff, skyI: 1.5, az: 2.3, el: .95, cloud: .6, exp: .95, fog: 0xd3e3ee, env: .55, warm: 0 },
  sunset: { top: 0x1d2f66, mid: 0x8a6fa0, low: 0xffb061, sun: 0xffb577, sunI: 5.0, sky: 0x93a6e0, skyI: 1.3, az: 2.0, el: .24, cloud: 1, exp: 1.12, fog: 0xb58fa0, env: .5, warm: .02 },
  overcast: { top: 0x6e7f90, mid: 0x9fb0bd, low: 0xccd5da, sun: 0xf2f4ff, sunI: 1.6, sky: 0xc8d6e6, skyI: 2.2, az: 2.2, el: .8, cloud: 1.2, exp: 1.02, fog: 0xbcc8cf, env: .7, warm: -.03 },
  night: { top: 0x04081a, mid: 0x0d1a3c, low: 0x24386a, sun: 0xeaf1ff, sunI: 3.6, sky: 0x5a78c0, skyI: .9, az: 2.2, el: .85, cloud: .25, exp: 1.08, fog: 0x1a2748, env: .4, warm: -.04 }
};
export function buildWorld(scene, renderer) {
  const W = { group: new T.Group() }; scene.add(W.group); const R = rng(7);
  // ---- sky dome
  const skyU = { top: { value: new T.Color() }, mid: { value: new T.Color() }, low: { value: new T.Color() }, sunC: { value: new T.Color() }, sunD: { value: new T.Vector3(0, 1, 0) }, cl: { value: 1 }, t: { value: 0 } };
  const sky = new T.Mesh(new T.SphereGeometry(600, 48, 24), new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: skyU,
    vertexShader: 'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 d;uniform vec3 top,mid,low,sunC,sunD;uniform float cl,t;${NOISE}
    void main(){vec3 n=normalize(d);float y=max(n.y,0.);vec3 c=mix(low,mid,smoothstep(0.,.2,y));c=mix(c,top,smoothstep(.14,.75,y));
    float s=max(dot(n,sunD),0.);c+=sunC*(pow(s,900.)*14.+pow(s,60.)*.35+pow(s,7.)*.16);
    vec2 q=n.xz/(n.y+.18)*1.35+vec2(t*.004,0.);float f=fbm(q+fbm(q*2.)*.35);float m=smoothstep(.5,.78,f)*cl*smoothstep(.02,.16,y);
    float lit=clamp(.55+.8*(fbm(q+sunD.xz*.12)-f)+.35*s,0.,1.3);c=mix(c,mix(mix(mid,top,.35)*.9,mix(vec3(1.),sunC,.35)*1.12,lit),clamp(m,0.,.92));
    gl_FragColor=vec4(c,1.);}` })); sky.renderOrder = -10; sky.frustumCulled = false; W.group.add(sky); W.sky = sky;
  // ---- lights
  const sun = new T.DirectionalLight(0xffffff, 4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0004; sun.shadow.normalBias = .02; scene.add(sun, sun.target);
  const dome = new T.DirectionalLight(0xffffff, 1); dome.castShadow = true; dome.shadow.mapSize.set(1024, 1024); dome.shadow.bias = -.0008; dome.shadow.normalBias = .03; dome.shadow.radius = 6; scene.add(dome, dome.target);
  const hemi = new T.HemisphereLight(0xffffff, 0x4a6a2a, .5); scene.add(hemi); const rim = new T.DirectionalLight(0xffffff, 0); scene.add(rim, rim.target);
  Object.assign(W, { sun, dome, hemi, rim }); scene.fog = new T.Fog(0xffffff, 95, 620);
  // ---- outfield
  const gmat = new T.MeshStandardMaterial({ color: 0xffffff, roughness: .95, metalness: 0 });
  gmat.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;' + NOISE).replace('#include <map_fragment>', `
      vec2 g=vW.xz;float dist=length(vViewPosition);
      float st=smoothstep(-.04,.04,sin(g.x*3.14159/4.6));
      vec3 a=vec3(.075,.215,.03),b=vec3(.125,.31,.045);vec3 col=mix(a,b,st);
      float big=fbm(g*.13);col*=.82+.36*big;col=mix(col,vec3(.21,.29,.07),smoothstep(.56,.8,fbm(g*.42+9.))*.35);
      float near=1.-smoothstep(4.,26.,dist);float bl=vn(g*vec2(150.,60.))*.6+vn(g*vec2(330.,170.))*.4;col*=mix(1.,.45+1.1*bl,near*.85);
      float midn=1.-smoothstep(20.,90.,dist);col*=mix(1.,.8+.4*vn(g*18.),midn);
      float wr=smoothstep(3.2,1.7,abs(g.x))*smoothstep(-6.,-1.,g.y)*smoothstep(27.,21.,g.y);col=mix(col,vec3(.30,.31,.13),wr*.3*fbm(g*2.3));
      diffuseColor.rgb=col;`);
  };
  const ground = new T.Mesh(new T.CircleGeometry(140, 96), gmat); ground.rotation.x = -Math.PI / 2; ground.position.y = -.012; ground.receiveShadow = true; W.group.add(ground);
  // ---- the strip
  const pt = canvasTex(1024, 4096, (g, w, h) => {
    const sx = w / 3.05, sz = h / 23.2, X = x => (x + 1.525) * sx, Z = z => (z + 1.54) * sz; const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#c7a06a'); gr.addColorStop(.5, '#d3b07a'); gr.addColorStop(1, '#c59d67'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 26000; i++) { const a = R(); g.fillStyle = a < .5 ? `rgba(120,86,48,${.03 + .09 * R()})` : `rgba(240,214,166,${.03 + .1 * R()})`; const r = 1 + R() * R() * 13; g.beginPath(); g.ellipse(R() * w, R() * h, r, r * (1 + R() * 2.4), 0, 0, 7); g.fill(); }
    for (let i = 0; i < 420; i++) { g.fillStyle = `rgba(118,128,58,${.05 + .1 * R()})`; g.beginPath(); g.ellipse(R() * w, R() * h, 8 + 30 * R(), 20 + 60 * R(), 0, 0, 7); g.fill(); }
    for (let i = 0; i < 240; i++) { let x = R() * w, y = R() * h; g.strokeStyle = `rgba(88,58,30,${.12 + .25 * R()})`; g.lineWidth = .7 + R() * 1.5; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 6; k++) { x += (R() - .5) * 50; y += (R() - .3) * 46; g.lineTo(x, y); } g.stroke(); }
    for (const [cx, cz, rx, rz] of [[-.55, 18.7, .35, .8], [.45, 1.3, .3, .7], [-.4, 1.2, .3, .6], [.55, 18.6, .3, .7]]) for (let i = 0; i < 900; i++) { const a = R() * 7, q = Math.sqrt(R()); g.fillStyle = `rgba(${R() < .6 ? '108,72,38' : '226,192,140'},${.05 + .15 * R()})`; g.beginPath(); g.ellipse(X(cx + Math.cos(a) * rx * q), Z(cz + Math.sin(a) * rz * q), 2 + 9 * R(), 3 + 12 * R(), R() * 3, 0, 7); g.fill(); }
    const line = (x0, z0, x1, z1, th = .05) => { for (let i = 0; i < 3; i++) { g.strokeStyle = `rgba(255,255,255,${.5})`; g.lineWidth = th * sx * (1 - .14 * i); g.beginPath(); g.moveTo(X(x0), Z(z0)); g.lineTo(X(x1), Z(z1)); g.stroke(); } };
    for (const [z, d] of [[0, 1], [PITCH, -1]]) { line(-1.32, z, 1.32, z); line(-1.5, z + d * CREASE, 1.5, z + d * CREASE); for (const s of [-1.32, 1.32]) line(s, z - d * 1.2, s, z + d * CREASE); }
  }, { aniso: 16 });
  const pb = canvasTex(1024, 1024, (g, w, h) => { g.fillStyle = '#808080'; g.fillRect(0, 0, w, h); for (let i = 0; i < 22000; i++) { const v = R() * 255 | 0; g.fillStyle = `rgba(${v},${v},${v},.13)`; const r = 1 + R() * 5; g.beginPath(); g.ellipse(R() * w, R() * h, r, r * (1 + R()), R() * 3, 0, 7); g.fill(); } for (let i = 0; i < 120; i++) { let x = R() * w, y = R() * h; g.strokeStyle = 'rgba(20,20,20,.5)'; g.lineWidth = 1 + R(); g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 5; k++) { x += (R() - .5) * 90; y += (R() - .5) * 90; g.lineTo(x, y); } g.stroke(); } }, { srgb: false, repeat: [1, 7] });
  const strip = new T.Mesh(new T.PlaneGeometry(3.05, 23.2), new T.MeshStandardMaterial({ map: pt, bumpMap: pb, bumpScale: 1.6, roughness: .92 })); strip.rotation.x = -Math.PI / 2; strip.rotation.z = 0; strip.position.set(0, .001, PITCH / 2); strip.receiveShadow = true;
  { const uv = strip.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setY(i, uv.getY(i)); } W.group.add(strip); W.strip = strip;
  // ---- real grass blades beside the strip, where cameras get low
  { const N = 90000, bg = new T.BufferGeometry(); bg.setAttribute('position', new T.Float32BufferAttribute([-.0035, 0, 0, .0035, 0, 0, .0022, .5, .1, -.0022, .5, .1, 0, 1, .36], 3)); bg.setIndex([0, 1, 2, 0, 2, 3, 3, 2, 4]); bg.setAttribute('normal', new T.Float32BufferAttribute([0, 1, .2, 0, 1, .2, 0, 1, .1, 0, 1, .1, 0, 1, 0], 3));
    const m = new T.InstancedMesh(bg, new T.MeshStandardMaterial({ color: 0xffffff, roughness: .8, side: T.DoubleSide }), N), o = new T.Object3D(), c = new T.Color();
    for (let i = 0; i < N; i++) { const s = R() < .5 ? -1 : 1, x = s * (1.5 + Math.pow(R(), 1.5) * 3.4), z = -4 + R() * 30; o.position.set(x + (R() - .5) * .05, -.012, z); o.rotation.set((R() - .5) * .8, R() * 6.3, 0); const q = .012 + R() * .02; o.scale.set(.8, q, .03); o.updateMatrix(); m.setMatrixAt(i, o.matrix); const st = Math.sin(x * Math.PI / 4.6) > 0; c.setRGB(...(st ? [.17, .40, .07] : [.11, .29, .05])).multiplyScalar(.8 + R() * .6); m.setColorAt(i, c); }
    m.receiveShadow = true; W.group.add(m); W.blades = m; }
  // ---- stands
  const stand = new T.Group(); W.group.add(stand); const conc = new T.MeshStandardMaterial({ color: 0xb9b4ab, roughness: .9 }), dark = new T.MeshStandardMaterial({ color: 0x2c3440, roughness: .8 }), white = new T.MeshStandardMaterial({ color: 0xf1f0ec, roughness: .6 });
  const RAD = 76, EL = (a, r) => [Math.sin(a) * r, PITCH / 2 + Math.cos(a) * r * 1.04];
  const ring = (prof, mat, a0 = 0, a1 = Math.PI * 2, seg = 96) => { const p = [], idx = []; for (let i = 0; i <= seg; i++) { const a = a0 + (a1 - a0) * i / seg; for (const [r, y] of prof) { const [x, z] = EL(a, RAD + r); p.push(x, y, z); } } const n = prof.length; for (let i = 0; i < seg; i++) for (let k = 0; k < n - 1; k++) { const q = i * n + k; idx.push(q, q + 1, q + n, q + 1, q + n + 1, q + n); } const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(p, 3)); g.setIndex(idx); const f = g.toNonIndexed(); f.computeVertexNormals(); const m = new T.Mesh(f, mat); m.material.side = T.DoubleSide; stand.add(m); return m; };
  ring([[0, 0], [0, 1.6], [1, 1.6], [20, 11], [20, 14.5]], conc); ring([[17, 14.5], [17, 16], [18, 16], [36, 28], [36, 34]], conc); ring([[16.9, 14.4], [16.9, 16.1]], new T.MeshStandardMaterial({ color: 0x17325f, roughness: .5 }));
  ring([[14, 33.2], [37, 35.6], [37, 36.1], [14, 33.6]], white); ring([[14, 32.6], [14, 34]], new T.MeshStandardMaterial({ color: 0x17325f, roughness: .5 }));
  { const g = new T.CylinderGeometry(.22, .22, 19, 6); const m = new T.InstancedMesh(g, white, 60), o = new T.Object3D(); for (let i = 0; i < 60; i++) { const [x, z] = EL(i / 60 * Math.PI * 2, RAD + 19); o.position.set(x, 24, z); o.updateMatrix(); m.setMatrixAt(i, o.matrix); } stand.add(m); }
  // crowd: two instanced shapes, coloured shirts and heads, gently moving
  { const pg = new T.CapsuleGeometry(.24, .42, 2, 6), hg = new T.SphereGeometry(.14, 6, 5), rows = []; for (let r = 0; r < 15; r++) rows.push([1.6 + r * 1.27, 1.9 + r * .63]); for (let r = 0; r < 14; r++) rows.push([18.6 + r * 1.27, 16.3 + r * .85]);
    const P = []; for (const [r, y] of rows) { const n = Math.floor(2 * Math.PI * (RAD + r) / .78); for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, sec = (a * 24 / Math.PI / 2) % 1; if (sec < .045 || R() < .1) continue; P.push([a + (R() - .5) * .003, r, y + R() * .12]); } }
    const cu = { t: { value: 0 }, amp: { value: .05 } }; W.crowd = cu; const cm = new T.MeshLambertMaterial({ color: 0xffffff }); cm.onBeforeCompile = s => { s.uniforms.uT = cu.t; s.uniforms.uA = cu.amp; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uT,uA;').replace('#include <begin_vertex>', `#include <begin_vertex>\nfloat ph=instanceMatrix[3].x*3.7+instanceMatrix[3].z*2.3;transformed.y+=uA*max(0.,sin(uT*(5.+fract(ph)*4.)+ph));`); };
    const a = new T.InstancedMesh(pg, cm, P.length), b = new T.InstancedMesh(hg, cm, P.length), o = new T.Object3D(), c = new T.Color(), cols = [0xf4f1ea, 0xf4f1ea, 0xe8e2d4, 0x2456a8, 0x2456a8, 0x1f7bc4, 0xc8352f, 0xe08a26, 0xe9c23a, 0x2f8f57, 0x59606e, 0x31343d, 0x8a4f7d, 0xd7dbe2], sk = [0x8a5a3c, 0x6b4229, 0xa87350, 0xc99672, 0x4b2e1e];
    P.forEach(([q, r, y], i) => { const [x, z] = EL(q, RAD + r); o.position.set(x, y + .3, z); o.rotation.y = q + Math.PI; o.updateMatrix(); a.setMatrixAt(i, o.matrix); o.position.y += .56; o.updateMatrix(); b.setMatrixAt(i, o.matrix); a.setColorAt(i, c.set(cols[R() * cols.length | 0]).multiplyScalar(.75 + R() * .35)); b.setColorAt(i, c.set(sk[R() * sk.length | 0])); }); a.frustumCulled = b.frustumCulled = false; stand.add(a, b); W.crowdN = P.length; }
  // floodlights
  W.lampMat = new T.MeshBasicMaterial({ color: 0xffffff }); W.lampMat.toneMapped = false; for (const a of [.62, 2.42, 3.86, 5.66]) { const [x, z] = EL(a, RAD + 42), g = new T.Group(); const pole = new T.Mesh(new T.CylinderGeometry(.7, 1.2, 58, 10), white); pole.position.y = 29; const head = new T.Mesh(new T.BoxGeometry(15, 10, 1), dark); head.position.y = 60; const lm = new T.InstancedMesh(new T.CircleGeometry(.85, 14), W.lampMat, 35), o = new T.Object3D(); for (let i = 0; i < 35; i++) { o.position.set((i % 7 - 3) * 2.05, 60 + (Math.floor(i / 7) - 2) * 1.9, .62); o.updateMatrix(); lm.setMatrixAt(i, o.matrix); } g.add(pole, head, lm); g.position.set(x, 0, z); g.rotation.y = a + Math.PI; W.group.add(g); }
  // boundary boards, rope, sight screens
  const ads = canvasTex(4096, 128, (g, w, h) => { const it = [['#0c2348', '#ffffff', BRAND.board], ['#e9e4d8', '#12305e', 'SEAM + SWING'], ['#b3261e', '#ffffff', 'CRICKET, EXPLAINED'], ['#0f6b4a', '#ffffff', 'KEEP ONE SIDE SHINY'], ['#f0b429', '#1b1b1b', 'WATCH THE BALL'], ['#12305e', '#ffd35c', BRAND.board], ['#ffffff', '#b3261e', 'SWING IT'], ['#1b1f27', '#ffffff', 'NEW BALL, NEW STORY']]; it.forEach(([b, f, t], i) => { const x = i * w / 8; g.fillStyle = b; g.fillRect(x, 0, w / 8, h); g.fillStyle = f; g.font = '900 58px Inter, Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(t, x + w / 16, h / 2 + 4, w / 8 - 40); }); }, { repeat: [5, 1] });
  { const g = new T.CylinderGeometry(RAD - 3, RAD - 3, 1.05, 120, 1, true), m = new T.Mesh(g, new T.MeshStandardMaterial({ map: ads, side: T.BackSide, roughness: .55 })); ads.repeat.set(-5, 1); m.scale.z = 1.04; m.position.set(0, .5, PITCH / 2); W.group.add(m); const rope = new T.Mesh(new T.TorusGeometry(RAD - 8, .09, 6, 160), white); rope.rotation.x = Math.PI / 2; rope.scale.y = 1.04; rope.position.set(0, .06, PITCH / 2); W.group.add(rope); }
  for (const s of [-1, 1]) { const m = new T.Mesh(new T.BoxGeometry(15, 6.4, .3), white); m.position.set(0, 3.4, PITCH / 2 + s * (RAD * 1.04 - 2.2)); W.group.add(m); }
  // ---- stumps
  const wood = canvasTex(64, 512, (g, w, h) => { const q = g.createLinearGradient(0, 0, w, 0); q.addColorStop(0, '#d9ad6c'); q.addColorStop(.5, '#f0cd92'); q.addColorStop(1, '#d2a463'); g.fillStyle = q; g.fillRect(0, 0, w, h); for (let i = 0; i < 90; i++) { g.strokeStyle = `rgba(130,84,36,${.06 + .16 * R()})`; g.lineWidth = .5 + R(); g.beginPath(); const x = R() * w; g.moveTo(x, 0); g.bezierCurveTo(x + 5, h * .3, x - 5, h * .6, x + 3 * R(), h); g.stroke(); } g.fillStyle = '#17325f'; g.fillRect(0, h * .3, w, h * .1); g.fillStyle = '#fff'; g.fillRect(0, h * .29, w, 4); g.fillRect(0, h * .4, w, 4); });
  const wm = W.woodMat = new T.MeshPhysicalMaterial({ map: wood, roughness: .42, clearcoat: .5, clearcoatRoughness: .3 });
  const lat = (pts, s = 20) => new T.LatheGeometry(pts.map(p => new T.Vector2(p[0], p[1])), s);
  const sg = lat([[0, -.3555], [.004, -.3555], [.018, -.31], [.018, .33], [.0185, .335], [.0165, .342], [.017, .3555], [.007, .3555], [.006, .347], [0, .347]]), bgx = lat([[0, -.0555], [.005, -.055], [.0062, -.045], [.0062, -.03], [.0098, -.024], [.0098, .012], [.0062, .018], [.0062, .044], [.005, .0555], [0, .0555]], 14);
  const wicket = z => { const g = new T.Group(), s = [], b = []; for (let i = -1; i < 2; i++) { const m = new T.Mesh(sg, wm); m.position.set(i * .0965, .3555, z); m.castShadow = m.receiveShadow = true; g.add(m); s.push(m); } for (const i of [-1, 1]) { const m = new T.Mesh(bgx, wm); m.rotation.z = Math.PI / 2; m.position.set(i * .0485, .716, z); m.castShadow = true; g.add(m); b.push(m); } W.group.add(g); return { g, s, b, z }; };
  W.bat = wicket(0); W.bowl = wicket(PITCH);
  W.resetWicket = w => { w.s.forEach((m, i) => { m.position.set((i - 1) * .0965, .3555, w.z); m.quaternion.identity(); }); w.b.forEach((m, i) => { m.position.set((i ? 1 : -1) * .0485, .716, w.z); m.quaternion.setFromAxisAngle(new T.Vector3(0, 0, 1), Math.PI / 2); }); };
  // ---- environment light for reflections
  const pm = new T.PMREMGenerator(renderer), es = new T.Scene(), esky = sky.clone(), eg = new T.Mesh(new T.CircleGeometry(500, 24), new T.MeshBasicMaterial({ color: 0x3d5a22 })); eg.rotation.x = -Math.PI / 2; eg.position.y = -6; es.add(esky, eg); const cache = {};
  W.sunDir = new T.Vector3();
  W.setSky = name => { const k = SKIES[name] || SKIES.golden; W.look = k; skyU.top.value.set(k.top); skyU.mid.value.set(k.mid); skyU.low.value.set(k.low); skyU.sunC.value.set(k.sun); W.sunDir.set(Math.sin(k.az) * Math.cos(k.el), Math.sin(k.el), Math.cos(k.az) * Math.cos(k.el)); skyU.sunD.value.copy(W.sunDir); skyU.cl.value = k.cloud;
    sun.color.set(k.sun); sun.intensity = k.sunI; dome.color.set(k.sky); dome.intensity = k.skyI; hemi.color.set(k.sky); hemi.groundColor.set(0x5a6d35); hemi.intensity = k.skyI * .42; scene.fog.color.set(k.fog); W.lampMat.color.setScalar(name === 'night' ? 14 : name === 'sunset' ? 7 : 1.1); if (!cache[name]) cache[name] = pm.fromScene(es, 0, .1, 1000).texture; scene.environment = cache[name]; scene.environmentIntensity = k.env; };
  // shadow boxes hug whatever the camera is looking at
  W.aimLights = (c, size, jx = 0, jy = 0, dd = null) => {
    const up = Math.abs(W.sunDir.y) > .95 ? new T.Vector3(1, 0, 0) : new T.Vector3(0, 1, 0), rx = new T.Vector3().crossVectors(up, W.sunDir).normalize(), ry = new T.Vector3().crossVectors(W.sunDir, rx);
    const D = W.sunDir.clone().addScaledVector(rx, jx).addScaledVector(ry, jy).normalize(); sun.target.position.copy(c); sun.position.copy(c).addScaledVector(D, size * 4 + 20); const sc = sun.shadow.camera; sc.left = sc.bottom = -size; sc.right = sc.top = size; sc.near = 1; sc.far = size * 8 + 40; sc.updateProjectionMatrix(); sun.target.updateMatrixWorld();
    const E = dd || new T.Vector3(-.35, .85, .25).normalize(); dome.target.position.copy(c); dome.position.copy(c).addScaledVector(E, size * 4 + 20); const dc = dome.shadow.camera; dc.left = dc.bottom = -size; dc.right = dc.top = size; dc.near = 1; dc.far = size * 8 + 40; dc.updateProjectionMatrix(); dome.target.updateMatrixWorld();
  };
  W.tick = t => { skyU.t.value = t; W.crowd.t.value = t; };
  W.setSky('golden'); return W;
}
