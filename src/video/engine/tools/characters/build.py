"""Builds cricket players from CC0 MakeHuman data: body + clothes + hair, reduced skeleton, skin weights."""
from mh import *
CAT=json.load(open(A+'catalog.json'))
PMAP={}  # source bone -> reduced bone
def rb(n):
    s='.L' if n.endswith('.L') else '.R' if n.endswith('.R') else ''
    b=n[:-2] if s else n
    if b in('root','pelvis'): return 'hips'
    if b in('spine05','spine04'): return 'spine1'
    if b in('spine03','spine02'): return 'spine2'
    if b in('spine01','breast'): return 'chest'
    if b.startswith('neck'): return 'neck'
    if b in('clavicle','shoulder01'): return 'clav'+s
    if b=='upperarm01': return 'uparm'+s
    if b=='upperarm02': return 'uparm'+s
    if b=='lowerarm01': return 'loarm'+s
    if b=='lowerarm02': return 'twist'+s
    if b=='wrist' or b.startswith('metacarpal'): return 'hand'+s
    if b.startswith('finger'): return b.replace('finger','f')+s
    if b.startswith('upperleg'): return 'thigh'+s
    if b.startswith('lowerleg'): return 'calf'+s
    if b=='foot': return 'foot'+s
    if b.startswith('toe'): return 'toe'+s
    return 'head'
BN=[b['name'] for b in BM['bones']]
SK=[('hips',None,'root','tail'),('spine1','hips','spine05','head'),('spine2','spine1','spine03','head'),('chest','spine2','spine01','head'),('neck','chest','neck01','head'),('head','neck','head','head')]
for s in('.L','.R'):
    SK+=[('clav'+s,'chest','clavicle'+s,'head'),('uparm'+s,'clav'+s,'upperarm01'+s,'head'),('loarm'+s,'uparm'+s,'lowerarm01'+s,'head'),('twist'+s,'loarm'+s,'lowerarm02'+s,'head'),('hand'+s,'loarm'+s,'wrist'+s,'head')]
    for f in range(1,6):
        for k in range(1,4): SK.append((f'f{f}-{k}{s}','hand'+s if k==1 else f'f{f}-{k-1}{s}',f'finger{f}-{k}{s}','head'))
    SK+=[('thigh'+s,'hips','upperleg01'+s,'head'),('calf'+s,'thigh'+s,'lowerleg01'+s,'head'),('foot'+s,'calf'+s,'foot'+s,'head'),('toe'+s,'foot'+s,'toe2-1'+s,'head')]
RN=[k[0] for k in SK]; RI={n:i for i,n in enumerate(RN)}
W=np.zeros((BM['vertexCount'],len(RN)))
o=B['wOff']; vi=np.repeat(np.arange(BM['vertexCount']),np.diff(o)); np.add.at(W,(vi,np.array([RI[rb(BN[b])] for b in B['wBone']])),B['wVal'])
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
def human(race='caucasian',muscle=.6,height=.3,extra={},age='young'):
    ms={'maxmuscle':muscle,'averagemuscle':1-muscle}; ws={}
    r=race if isinstance(race,dict) else {race:1}
    for k,w in r.items(): ws[f'macrodetails/{k}-male-{age}']=w
    for m,w in ms.items():
        ws[f'macrodetails/universal-male-{age}-{m}-averageweight']=w
        ws[f'macrodetails/height/male-{age}-{m}-averageweight-{"max" if height>0 else "min"}height']=w*abs(height)
        ws[f'macrodetails/proportions/male-{age}-{m}-averageweight-idealproportions']=w*.7
    ws={k:v for k,v in ws.items() if k in TM['targets']}; ws.update(extra)
    return morph(ws)
def tri(sizes,fv,fu):
    out=[];p=0
    for s in sizes.astype(int).tolist():
        for k in range(1,s-1): out+=[(p,p+k),] ; out[-1]=(p,p+k,p+k+1)
        p+=s
    t=np.array(out); return fv[t],fu[t]
def split(P,N,UV,Wt,tv,tu):
    key=tv.astype('i8')*1000003+tu; u,ix,inv=np.unique(key.reshape(-1),return_index=True,return_inverse=True)
    v=tv.reshape(-1)[ix]; t=tu.reshape(-1)[ix]
    return dict(P=P[v],N=N[v],UV=UV[t],W=Wt[v],F=inv.reshape(-1,3),src=v)
def normals(P,t):
    n=np.zeros_like(P); f=np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]])
    for k in range(3): np.add.at(n,t[:,k],f)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
FQ=B['faceVerts'].reshape(-1,4); FU=B['faceUVs'].reshape(-1,4)
def body(V,hide=()):
    h=np.zeros(len(V),bool); h[13380:]=True; ok=~h[FQ].any(1)
    q,u=FQ[ok],FU[ok]; t=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); tu=np.concatenate([u[:,[0,1,2]],u[:,[0,2,3]]])
    N=normals(V,t); d=np.zeros(len(V),bool); d[list(hide)]=True; k=~d[t].any(1); return split(V,N,B['uvs'].reshape(-1,2),W,t[k],tu[k])
def proxy(path,V):
    m,a=pack(path); r=a['refs'].reshape(-1,3); w=a['weights'].reshape(-1,3); of=a['offsets'].reshape(-1,3)
    sc=np.array([abs(V[s[0]][i]-V[s[1]][i])/s[2] for i,s in enumerate(m['scale'])]) if m.get('scale') else np.ones(3)
    P=(V[r]*w[...,None]).sum(1)+of*sc; wt=(W[r]*w[...,None]).sum(1); wt=np.maximum(wt,0); wt/=np.maximum(wt.sum(1,keepdims=True),1e-9)
    tv,tu=tri(a['faceSizes'],a['faceVerts'],a['faceUVs']); N=normals(P,tv); x=split(P,N,a['uvs'].reshape(-1,2),wt,tv,tu); x['del']=a['deleteVerts'] if 'deleteVerts' in a else []; x['meta']=m; return x
def item(kind,id): return next(i for i in CAT[kind] if i['id']==id)
def joints(V):
    J=BM['joints']; bones={b['name']:b for b in BM['bones']}; g=lambda n:V[J[n]].mean(0)
    return {k:(g(bones[src][at])) for k,_,src,at in SK}
