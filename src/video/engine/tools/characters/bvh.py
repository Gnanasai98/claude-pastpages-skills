import numpy as np
from scipy.spatial.transform import Rotation as R
class BVH:
    def __init__(s,path):
        L=open(path).read().split('\n'); s.n=[];s.p=[];s.o=[];s.ch=[];st=[];i=0;end=False;s.e={}
        while 'MOTION' not in L[i]:
            w=L[i].split()
            if w and w[0] in('ROOT','JOINT'): s.n.append(w[1]);s.p.append(st[-1] if st else -1);st.append(len(s.n)-1);s.o.append(None);s.ch.append(None)
            elif w and w[0]=='End': end=True
            elif w and w[0]=='OFFSET':
                v=[float(x) for x in w[1:]]
                if end: s.e[st[-1]]=v
                else: s.o[st[-1]]=v
            elif w and w[0]=='CHANNELS': s.ch[st[-1]]=w[2:]
            elif w and w[0]=='}':
                if end: end=False
                else: st.pop()
            i+=1
        s.N=int(L[i+1].split()[1]); s.dt=float(L[i+2].split()[2]); s.D=np.array([[float(x) for x in l.split()] for l in L[i+3:i+3+s.N]]); s.o=np.array(s.o); s.I={k:i for i,k in enumerate(s.n)}
    def fk(s,fr):
        D=s.D[fr]; G=[];X=[];c=0
        for i in range(len(s.n)):
            ch=s.ch[i]; k=len(ch); d=D[:,c:c+k]; c+=k; pos=np.repeat(s.o[i][None],len(fr),0).astype(float)
            if k==6: pos=d[:,:3]; d=d[:,3:]
            r=R.from_euler(''.join(a[0] for a in ch[-3:]),d,degrees=True)
            if s.p[i]<0: G.append(r);X.append(pos)
            else: X.append(X[s.p[i]]+G[s.p[i]].apply(pos)); G.append(G[s.p[i]]*r)
        return G,np.array(X)
