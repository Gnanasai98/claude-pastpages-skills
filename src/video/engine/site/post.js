// Film look: many sub-samples per frame give real motion blur, depth of field, soft shadows and clean edges.
import * as T from './three.js';
const VS = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
export function makePost(R, w, h) {
  const F = (a, b, o = {}) => new T.WebGLRenderTarget(a, b, { type: T.HalfFloatType, ...o }), sc = new T.Scene(), cam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1), q = new T.Mesh(new T.PlaneGeometry(2, 2)); q.frustumCulled = false; sc.add(q);
  const P = { rt: F(w, h, { depthBuffer: true }), acc: new T.WebGLRenderTarget(w, h, { type: T.FloatType, minFilter: T.LinearFilter, magFilter: T.LinearFilter }), mips: [] };
  for (let i = 1; i < 7; i++) P.mips.push([F(Math.max(2, w >> i), Math.max(2, h >> i)), F(Math.max(2, w >> i), Math.max(2, h >> i))]);
  const mat = (fs, u, o = {}) => new T.ShaderMaterial({ vertexShader: VS, fragmentShader: fs, uniforms: u, depthTest: false, depthWrite: false, ...o });
  const add = mat('varying vec2 v;uniform sampler2D a;uniform float k;void main(){gl_FragColor=vec4(min(texture2D(a,v).rgb,vec3(24.))*k,1.);}', { a: { value: null }, k: { value: 1 } }, { blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneFactor, blendEquation: T.AddEquation });
  const down = mat('varying vec2 v;uniform sampler2D a;uniform vec2 p;uniform float th;void main(){vec3 c=vec3(0.);for(int i=0;i<4;i++){vec2 o=vec2(float(i%2)-.5,float(i/2)-.5)*p*2.;vec3 s=texture2D(a,v+o).rgb;if(th>0.){float l=max(s.r,max(s.g,s.b));s*=max(l-th,0.)/max(l,1e-4);s/=(1.+l*.12);}c+=s;}gl_FragColor=vec4(c*.25,1.);}', { a: { value: null }, p: { value: new T.Vector2() }, th: { value: 0 } });
  const blur = mat('varying vec2 v;uniform sampler2D a;uniform vec2 d;void main(){vec3 c=texture2D(a,v).rgb*.227;c+=(texture2D(a,v+d*1.384).rgb+texture2D(a,v-d*1.384).rgb)*.316;c+=(texture2D(a,v+d*3.23).rgb+texture2D(a,v-d*3.23).rgb)*.0703;gl_FragColor=vec4(c,1.);}', { a: { value: null }, d: { value: new T.Vector2() } });
  const fin = mat(`varying vec2 v;uniform sampler2D a,b1,b2,b3,b4,b5;uniform float ex,bl,vig,gr,sd,sat,con,warm,ca,fl,sharp;uniform vec3 tint;uniform vec2 px;
  float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+sd)*43758.5453);}
  vec3 agx(vec3 c){const mat3 m=mat3(.842479062253094,.0423282422610123,.0423756549057051,.0784335999999992,.878468636469772,.0784336,.0792237451477643,.0791661274605434,.879142973793104);c=m*c;c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.);vec3 x2=c*c,x4=x2*x2;c=15.5*x4*x2-40.14*x4*c+31.96*x4-6.868*x2*c+.4298*x2+.1191*c-.00232;return c;}
  vec3 agxI(vec3 c){const mat3 m=mat3(1.19687900512017,-.0528968517574562,-.0529716355144438,-.0980208811401368,1.15190312990417,-.0980434501171241,-.0990297440797205,-.0989611768448433,1.15107367264116);return pow(max(m*c,0.),vec3(2.2));}
  void main(){vec2 q=v-.5;vec3 c;c.r=texture2D(a,v+q*ca).r;c.g=texture2D(a,v).g;c.b=texture2D(a,v-q*ca).b;
    if(sharp>0.){vec3 n=(texture2D(a,v+vec2(px.x,0.)).rgb+texture2D(a,v-vec2(px.x,0.)).rgb+texture2D(a,v+vec2(0.,px.y)).rgb+texture2D(a,v-vec2(0.,px.y)).rgb)*.25;c=max(c+clamp(c-n,-.35,.35)*sharp,0.);}
    c+=bl*(texture2D(b1,v).rgb*.5+texture2D(b2,v).rgb*.7+texture2D(b3,v).rgb*.8+texture2D(b4,v).rgb*.8+texture2D(b5,v).rgb*.7);
    c*=ex*tint*vec3(1.+warm,1.,1.-warm);c=agx(c);float l=dot(c,vec3(.2126,.7152,.0722));c=l+(c-l)*sat;c=clamp(c,0.,1.);c=mix(c,c*c*(3.-2.*c),con);c=agxI(c);c=pow(c,vec3(1./2.2));
    c*=1.-vig*smoothstep(.25,.85,length(q*vec2(.85,1.)));c+=(h(v*vec2(1080.,1920.))-.5)*gr;c=mix(c,vec3(1.),fl);gl_FragColor=vec4(c,1.);}`,
    { a: { value: P.acc.texture }, ...Object.fromEntries([1, 2, 3, 4, 5].map(i => ['b' + i, { value: P.mips[i][0].texture }])), ex: { value: 1 }, bl: { value: .22 }, vig: { value: .32 }, gr: { value: .022 }, sd: { value: 0 }, sat: { value: 1.22 }, con: { value: .42 }, warm: { value: 0 }, ca: { value: .0012 }, fl: { value: 0 }, sharp: { value: .35 }, tint: { value: new T.Color(1, 1, 1) }, px: { value: new T.Vector2(1 / w, 1 / h) } });
  const go = (m, rt, clear = true) => { q.material = m; R.setRenderTarget(rt); if (clear) R.clear(); R.render(sc, cam); };
  P.u = fin.uniforms; R.autoClear = false;
  P.begin = () => { R.setRenderTarget(P.acc); R.setClearColor(0, 1); R.clear(); };
  P.sample = (scene, camera, k) => { R.setRenderTarget(P.rt); R.setClearColor(0, 1); R.clear(); R.render(scene, camera); add.uniforms.a.value = P.rt.texture; add.uniforms.k.value = k; go(add, P.acc, false); };
  P.end = () => { let src = P.acc; P.mips.forEach(([a, b], i) => { down.uniforms.a.value = src.texture; down.uniforms.p.value.set(.5 / a.width, .5 / a.height); down.uniforms.th.value = i ? 0 : 1.15; go(down, a); src = a; }); for (const [a, b] of P.mips) { blur.uniforms.a.value = a.texture; blur.uniforms.d.value.set(1 / a.width, 0); go(blur, b); blur.uniforms.a.value = b.texture; blur.uniforms.d.value.set(0, 1 / a.height); go(blur, a); } go(fin, null); };
  P.dispose = () => { P.rt.dispose(); P.acc.dispose(); for (const m of P.mips) for (const q of m) q.dispose(); for (const m of [add, down, blur, fin]) m.dispose(); };
  return P;
}
