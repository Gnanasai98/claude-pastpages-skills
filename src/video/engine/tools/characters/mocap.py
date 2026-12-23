"""Real captured movement (CMU mocap, free to use) -> our skeleton. Adds clips to site/assets/clips.json. usage: mocap.py <folder with .bvh>"""
import sys,os,json
from build import *
from bvh import BVH
from scipy.spatial.transform import Rotation as R, Slerp
from scipy.ndimage import gaussian_filter1d as gs
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../site/assets/clips.json'); SRC=sys.argv[1]
V=human('caucasian',.6,.12); JP={k:v*.1 for k,v in joints(V).items()}
MAP={'hips':'Hips','spine1':'LowerBack','spine2':'Spine','chest':'Spine1','neck':'Neck1','head':'Head'}
for a,b in(('.L','Left'),('.R','Right')): MAP.update({'clav'+a:b+'Shoulder','uparm'+a:b+'Arm','loarm'+a:b+'ForeArm','hand'+a:b+'Hand','thigh'+a:b+'UpLeg','calf'+a:b+'Leg','foot'+a:b+'Foot','toe'+a:b+'ToeBase'})
def ali(a,b): a=a/np.linalg.norm(a);b=b/np.linalg.norm(b); c=np.cross(a,b); s=np.linalg.norm(c); return R.from_rotvec(c/s*np.arctan2(s,a@b)) if s>1e-6 else R.identity()
NXT={'uparm':'loarm','loarm':'hand','thigh':'calf','calf':'foot','clav':'uparm'}
def ours(g,hip):
    X={'hips':hip}
    for k,p,_,_ in SK[1:]: X[k]=X[p]+g[p].apply(np.repeat((JP[k]-JP[p])[None],len(hip),0))
    return X
SOLE=min(JP['toe.L'][1],JP['foot.L'][1])
def ground(X): # lowest of ankle (minus its rest height) and toe (minus its rest height)
    return np.min([X[k+s][:,1]-JP[k+s][1] for k in('foot','toe') for s in('.L','.R')],0)
def take(f,a,b,fps,mode,yaw=0,smooth=2.):
    m=BVH(f'{SRC}/{f}.bvh'); G0,X0=m.fk(np.array([0])); fr=np.arange(a,b+1); G,X=m.fk(fr); I=m.I; C={}
    ln=lambda P,o=None:np.linalg.norm(P('calf.L')-P('thigh.L'))+np.linalg.norm(P('foot.L')-P('calf.L')); S=ln(lambda k:JP[k])/ln(lambda k:X0[I[MAP[k]],0])
    Yr=R.from_euler('y',yaw,degrees=True); g={}
    for k,p,_,_ in SK:
        base=k[:-2]; s=k[-2:]
        if k in MAP:
            c=ali(JP[NXT[base]+s]-JP[k],X0[I[MAP[NXT[base]+s]],0]-X0[I[MAP[k]],0]) if base in NXT else C[('loarm'+s)] if base=='hand' else R.identity()
            C[k]=c; g[k]=Yr*G[I[MAP[k]]]*G0[I[MAP[k]]].inv()*c
        else: g[k]=g[p]
    # smooth away marker jitter
    if smooth:
        for k in g:
            q=g[k].as_quat().copy()
            for t in range(1,len(q)):
                if q[t]@q[t-1]<0: q[t]*=-1
            q=gs(q,smooth,axis=0); g[k]=R.from_quat(q)
    hip=Yr.apply(X[0])*S; hip=gs(hip,smooth or .01,axis=0); off=ground(ours(g,hip))
    if mode=='stand': hip[:,1]-=gs(off,4)
    else: hip[:,1]-=np.percentile(off,4)
    q={}
    for k,p,_,_ in SK:
        Q=((g[p].inv()*g[k]) if p else g[k]).as_quat().copy()
        for t in range(1,len(Q)):
            if Q[t]@Q[t-1]<0: Q[t]*=-1
        q[k]=Q
    return q,hip,fps
def loop(q,hip,lo,hi,bl=10):
    n=len(hip); best=None
    for a in range(0,min(40,n-lo-bl)):
        for L in range(lo,min(hi,n-a-bl)):
            d=sum(1-np.abs((q[k][a:a+6]*q[k][a+L:a+L+6]).sum(1)).mean() for k in('thigh.L','thigh.R','calf.L','calf.R','uparm.L','uparm.R','loarm.L','loarm.R','hips','spine1'))
            if best is None or d<best[0]: best=(d,a,L)
    d,a,L=best; sp=(hip[a+L]-hip[a])/L; w=np.linspace(1,0,bl)[:,None]; o={}
    for k in q:
        x=q[k][a:a+L+1].copy(); y=q[k][a+L:a+L+bl].copy(); y*=np.sign((x[:bl]*y).sum(1,keepdims=True)); x[:bl]=x[:bl]*(1-w)+y*w; x/=np.linalg.norm(x,axis=1,keepdims=True); x[-1]=x[0]*np.sign(x[0]@x[-2]); o[k]=x
    h=hip[a:a+L+1].copy(); y=hip[a+L:a+L+bl]-(hip[a+L]-hip[a]); h[:bl]=h[:bl]*(1-w)+y*w; h[-1]=h[0]+hip[a+L]-hip[a]; print('loop err',round(d,4),'len',L/120,'speed m/s',sp*120); t=np.arange(L+1)[:,None]; v=np.array([sp[0],0,sp[2]]); h=h-v*t; h[:,0]-=h[:,0].mean(); h[:,2]-=h[:,2].mean(); return o,h,float(np.hypot(sp[0],sp[2])*120)
GY=-V[:13380,1].min()*.1
def put(name,q,hip,fps,**kw):
    hip=hip+np.array([0,GY,0])
    n=len(hip); d=(n-1)/120; m=int(round(d*fps)); T=np.arange(m+1)/m*(n-1); I0=np.clip(T.astype(int),0,n-2); u=(T-I0)[:,None]; o={}
    for k in q:
        x=q[k][I0]*(1-u)+q[k][I0+1]*u; x/=np.linalg.norm(x,axis=1,keepdims=True); o[k.replace('.','_')]=[round(float(v),4) for v in x.reshape(-1)] if np.abs(x-x[0]).max()>1e-3 else [round(float(v),4) for v in x[0]]
    h=hip[I0]*(1-u)+hip[I0+1]*u; CL[name]=dict(d=round(d,4),n=m+1,f=m/d,hip=[round(float(v),4) for v in h.reshape(-1)],q=o,**kw); print(name,round(d,2),'s',m+1,'frames hip',h[0].round(2),h[-1].round(2))
CL={k:v for k,v in json.load(open(OUT)).items() if k in('walk','idle','talk','jump0','jump1','dance','crouch','sprint','jog')}
q,h,_=take('124_13',520,720,60,'stand',smooth=1.6); rel=622-520; X=ours({k:None for k in q},h) if 0 else None
h[:,[0,2]]-=h[rel][[0,2]]; put('pitch',q,h,60,rel=rel/120)
q,h,_=take('09_01',0,148,60,'run'); q,h,s=loop(q,h,70,120); put('run',q,h,60,speed=s)
q,h,_=take('35_20',0,163,60,'run'); q,h,s=loop(q,h,80,130); put('trot',q,h,60,speed=s)
for nm,f,a,b in(('argue','80_48',380,1000),('explain','19_08',150,1400),('joy','79_69',120,720),('listen','80_48',1,280)):
    q,h,_=take(f,a,b,30,'stand'); h[:,[0,2]]-=h[:,[0,2]].mean(0); put(nm,q,h,30)
json.dump(CL,open(OUT,'w'),separators=(',',':')); print(os.path.getsize(OUT)/1e6,'MB')
