"""Quaternius UAL (CC0) clips -> our reduced skeleton (identity rest rotations)."""
import sys,pathlib; HERE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(HERE)); SITE=HERE.parents[1]/'site'
from build import *
from scipy.spatial.transform import Rotation as R, Slerp
f=open(HERE/'data/UAL1_Standard.glb','rb').read()
n=struct.unpack('<I',f[12:16])[0]; J=json.loads(f[20:20+n]); BB=f[28+n:]
def acc(i):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; c={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]; o=v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(BB,'f4',a['count']*c,o).reshape(-1,c).astype('f8')
N=J['nodes']; NI={x['name']:i for i,x in enumerate(N)}; PAR={c:i for i,x in enumerate(N) for c in x.get('children',[])}
def order():
    out=[]; 
    def go(i): out.append(i); [go(c) for c in N[i].get('children',[])]
    [go(i) for i in range(len(N)) if i not in PAR]; return out
ORD=order()
def sample(clip,ts):
    an=next(a for a in J['animations'] if a['name']==clip); rot={};pos={}
    for ch in an['channels']:
        s=an['samplers'][ch['sampler']]; t=acc(s['input'])[:,0]; y=acc(s['output']); k=ch['target']['node']; p=ch['target']['path']; tt=np.clip(ts,t[0],t[-1])
        if p=='rotation': rot[k]=Slerp(t,R.from_quat(y))(tt) if len(t)>1 else R.from_quat(np.repeat(y,len(ts),0))
        if p=='translation': pos[k]=np.stack([np.interp(tt,t,y[:,c]) for c in range(3)],1)
    G={};X={}
    for i in ORD:
        r=rot.get(i) if i in rot else R.from_quat(np.repeat([N[i].get('rotation',[0,0,0,1])],len(ts),0)); x=pos.get(i,np.repeat([N[i].get('translation',[0,0,0])],len(ts),0)).astype('f8')
        if i in PAR: X[i]=X[PAR[i]]+G[PAR[i]].apply(x); G[i]=G[PAR[i]]*r
        else: X[i]=x;G[i]=r
    return G,X
MAP={'hips':'pelvis','spine1':'spine_01','spine2':'spine_02','chest':'spine_03','neck':'neck_01','head':'Head'}
for a,b in(('.L','_l'),('.R','_r')):
    MAP.update({'clav'+a:'clavicle'+b,'uparm'+a:'upperarm'+b,'loarm'+a:'lowerarm'+b,'hand'+a:'hand'+b,'thigh'+a:'thigh'+b,'calf'+a:'calf'+b,'foot'+a:'foot'+b,'toe'+a:'ball'+b})
    for k,nm in enumerate(['thumb','index','middle','ring','pinky'],1):
        for q in(1,2,3): MAP[f'f{k}-{q}{a}']=f'{nm}_0{q}{b}'
V=human('caucasian',.6,.12); JP=joints(V)
G0,X0=sample('A_TPose',np.array([0.])); 
def ali(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b); return R.align_vectors([b],[a])[0]
CH={}
for k,p,_,_ in SK: CH.setdefault(p,k) if p else None
C={}
for k,p,_,_ in SK:
    base=k[:-2]; s=k[-2:]
    nx={'uparm':'loarm'+s,'loarm':'hand'+s,'hand':'f3-1'+s,'thigh':'calf'+s,'calf':'foot'+s,'clav':'uparm'+s}.get(base)
    if base.startswith('f') and base[1:2].isdigit() and base[-1] in '12': nx=f'{base[:-1]}{int(base[-1])+1}{s}'
    if nx and k in MAP: 
        a=JP[nx]-JP[k]; b=(X0[NI[MAP[nx]]]-X0[NI[MAP[k]]])[0]; C[k]=ali(a,b)
        if base in('uparm','loarm'):pass
    elif base.startswith('f') and base[-1]=='3': C[k]=C[k.replace('-3','-2')]
    else: C[k]=R.identity()
leg=lambda P,a,b,c:np.linalg.norm(P(a)-P(b))+np.linalg.norm(P(b)-P(c))
LM=leg(lambda q:JP[q]*.1,'thigh.L','calf.L','foot.L'); LU=leg(lambda q:X0[NI[MAP[q]]][0],'thigh.L','calf.L','foot.L'); S=LM/LU; print('scale',S)
out={}
for c,nm in {'Sprint_Loop':'sprint','Jog_Fwd_Loop':'jog','Walk_Loop':'walk','Idle_Loop':'idle','Idle_Talking_Loop':'talk','Jump_Start':'jump0','Jump_Land':'jump1','Dance_Loop':'dance','Crouch_Idle_Loop':'crouch'}.items():
    an=next(a for a in J['animations'] if a['name']==c); d=max(acc(s['input'])[-1,0] for s in an['samplers']); m=int(round(d*30)); ts=np.linspace(0,d,m+1); G,X=sample(c,ts); g={}
    for k,p,_,_ in SK:
        if k in MAP: i=NI[MAP[k]]; g[k]=G[i]*G0[i].inv()*C[k] if True else 0
        else: g[k]=g[p]
    q={}
    for k,p,_,_ in SK:
        l=(g[p].inv()*g[k]) if p else g[k]; Q=l.as_quat(); 
        for t in range(1,len(Q)):
            if Q[t]@Q[t-1]<0: Q[t]*=-1
        q[k.replace('.','_')]=[round(float(x),4) for x in Q.reshape(-1)] if np.abs(Q-Q[0]).max()>1e-3 else [round(float(x),4) for x in Q[0]]
    hp=X[NI['pelvis']]*S; out[nm]={'d':round(float(d),4),'n':m+1,'hip':[round(float(x),4) for x in hp.reshape(-1)],'q':q}; print(nm,d,m+1,hp[0].round(2))
json.dump(out,open(SITE/'assets/clips.json','w'),separators=(',',':'))
print(os.path.getsize(SITE/'assets/clips.json')); print({k:v.round(2).tolist() for k,v in JP.items() if k in('hips','head','uparm.L','loarm.L','hand.L','thigh.L','calf.L','foot.L','toe.L','chest')}, V[:13380,1].min())
