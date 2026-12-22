"""Voice clean-up with word times, plus the music bed and sound effects. Everything but the voice is synthesised here.

  python pp.py audio [slug]
  python src/audio/sound.py <folder with vo.wav and vo_timing.json> <site folder>

Writes <site>/lines.json (each line's place in vo.mp3 and its word times) and <site>/assets/{vo,music,sfx_*}.mp3.
"""
import json,re,subprocess,sys,tempfile,numpy as np,os
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=44100; IN=sys.argv[1]+'/'; SITE=sys.argv[2]+'/'; OUT=SITE+'assets/'; TMP=tempfile.mkdtemp()+'/_.wav'; rs=np.random.RandomState(4)
def rd(p): r=subprocess.run(['ffmpeg','-loglevel','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout; return np.frombuffer(r,'f4').astype('f8')
def flt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo/(SR/2),'high',output='sos'),x)
    if hi: x=sosfilt(butter(o,min(hi,SR*.49)/(SR/2),'low',output='sos'),x)
    return x
def save(n,x,br='128k'):
    x=np.asarray(x); x=np.clip(x,-1,1); a=(x*32767).astype('i2'); wavfile.write(TMP,SR,a); subprocess.run(['ffmpeg','-loglevel','error','-y','-i',TMP,'-b:a',br,OUT+n+'.mp3'],check=True)
# ---------- voice: gentle EQ + compression
v=rd(IN+'vo.wav'); L=json.load(open(IN+'vo_timing.json'))
v=flt(v,75); v=v+.35*flt(v,None,190)-.12*flt(flt(v,350),600)+.28*flt(v,4200); env=np.sqrt(np.convolve(v*v,np.ones(900)/900,'same')); g=np.minimum(1,(.13/np.maximum(env,1e-4))**.45)*1.0; g=np.convolve(g,np.ones(1500)/1500,'same'); v=v*g; v=np.tanh(v/np.abs(v).max()*1.7)/1.02
lines=[];buf=[];pos=0
for k,l in enumerate(L):
    a=max(0,int((l['start']-.03)*SR)); b=min(len(v),int((l['end']+.12)*SR)); x=v[a:b].copy(); n=len(x); e=np.sqrt(np.convolve(x*x,np.ones(660)/660,'same')); th=.035*e.max()*1.4; on=e>th
    i0=np.argmax(on); i1=n-np.argmax(on[::-1]); gaps=[];s=None
    for i in range(i0,i1,110):
        if not on[i]: s=i if s is None else s
        elif s is not None:
            if i-s>.055*SR: gaps.append((s,i))
            s=None
    ws=l['text'].split(); w8=[max(1.6,len(re.sub(r'[^a-zA-Z]','',w))+.9) for w in ws]; br=[j for j,w in enumerate(ws[:-1]) if re.search(r'[.,?!]$',w)]
    tot=sum(w8); cum=np.cumsum(w8)/tot; tm=i1-i0-sum(b-a for a,b in gaps)
    # choose, in order, the pause that best fits each punctuation mark
    def est(t): return t
    best=None
    from itertools import combinations
    G=gaps
    if len(G)>=len(br) and len(br):
        for c in combinations(range(len(G)),len(br)):
            cost=0; pa=i0; pw=0
            segs=[]; ok=True
            for j,gi in zip(br,c): segs.append((G[gi][0]-pa,cum[j]-pw)); pa=G[gi][1]; pw=cum[j]
            segs.append((i1-pa,1-pw)); r=np.array([s/max(w,1e-3) for s,w in segs]); cost=np.std(np.log(np.maximum(r,1)))-sum(G[g][1]-G[g][0] for g in c)/SR*1.2
            if best is None or cost<best[0]: best=(cost,c)
    out=[];cuts=[(i0,0)]
    parts=[]; st=i0; w0=0
    for j,gi in zip(br,best[1] if best else []): parts.append((st,G[gi][0],w0,j+1)); st=G[gi][1]; w0=j+1
    parts.append((st,i1,w0,len(ws)))
    for a0,b0,p,q in parts:
        W=np.array(w8[p:q]); c=np.concatenate([[0],np.cumsum(W)/W.sum()])
        for j in range(p,q): out.append([ws[j],round((a0+(b0-a0)*c[j-p])/SR,3),round((a0+(b0-a0)*c[j-p+1])/SR,3)])
    f=int(.008*SR); x[:f]*=np.linspace(0,1,f); x[-f:]*=np.linspace(1,0,f); lines.append({'text':l['text'],'a':round(pos/SR,4),'d':round(n/SR,4),'words':out}); buf.append(x); buf.append(np.zeros(int(.2*SR))); pos+=n+int(.2*SR)
save('vo',np.concatenate(buf)*.92,'160k')
# ---------- helpers
T=lambda d:np.arange(int(d*SR))/SR
nz=lambda d:rs.randn(int(d*SR))
def ad(d,a,r,c=3): t=T(d); return np.minimum(1,t/max(a,1e-4))*np.exp(-np.maximum(0,t-a)*c/r)
def rev(x,d=1.6,w=.25,hi=5000): ir=flt(nz(d),250,hi)*np.exp(-T(d)*5/d); ir/=np.sqrt((ir**2).sum()); y=np.concatenate([x,np.zeros(int(d*SR))]); return y+w*fftconvolve(y,ir)[:len(y)]
def mx(d,*it):
    o=np.zeros(int(d*SR)+1)
    for at,x in it: i=int(at*SR); n=min(len(x),len(o)-i); o[i:i+n]+=x[:n]
    return o
nrm=lambda x,p=.9:x/np.abs(x).max()*p
def sweep(d,f0,f1,q=.5,pk=.6): # band noise whose centre glides
    n=nz(d); t=T(d)/d; o=np.zeros(len(n)); B=24; H=len(n)//B
    for i in range(B+1):
        c=f0*(f1/f0)**(i/B); s=flt(n,c*(1-q*.6),c*(1+q)); w=np.clip(1-np.abs(np.arange(len(n))-i*H)/H,0,1); o+=s*w
    e=np.where(t<pk,(t/pk)**2,((1-t)/(1-pk))**1.6); return o*e
S={}
S['whoosh']=nrm(rev(sweep(.42,500,2600,.6,.55),.5,.12),.7); S['whooshlow']=nrm(rev(sweep(.7,160,900,.7,.6),.8,.2),.8)
S['flyby']=nrm(sweep(.75,2600,500,.35,.5)+.5*sweep(.75,700,220,.5,.5),.75)
def clack(f,d=.12): t=T(d); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r,a,k in[(1,1,42),(1.52,.6,60),(2.31,.45,80),(3.9,.3,110)])+.7*flt(nz(d),1500,9000)*np.exp(-t*160)
S['stumps']=nrm(rev(mx(1.0,(0,1.4*clack(640)),(.012,clack(890)),(.05,.7*clack(1130)),(.09,.5*clack(760)),(.17,.35*clack(1320)),(.31,.25*clack(980)),(.46,.18*clack(1210)),(0,1.1*np.sin(2*np.pi*(95*T(.3)-60*T(.3)**2))*np.exp(-T(.3)*13))),.9,.22),.95)
t=T(1.7); S['boom']=nrm(rev(np.sin(2*np.pi*(38*t+26*(1-np.exp(-t*9))/9*2))*np.exp(-t*3.1)+.25*flt(nz(1.7),40,260)*np.exp(-t*7),1.4,.2,900),.95)
S['release']=nrm(rev(mx(.4,(0,sweep(.3,900,3800,.5,.4)),(.08,.5*clack(1900,.05))),.4,.1),.6)
S['bounce']=nrm(mx(.3,(0,np.sin(2*np.pi*(120*T(.25)-120*T(.25)**2))*np.exp(-T(.25)*26)),(0,.4*flt(nz(.12),300,2400)*np.exp(-T(.12)*50))),.8)
step=lambda:flt(nz(.16),90,1500)*np.exp(-T(.16)*34)+.8*np.sin(2*np.pi*72*T(.16))*np.exp(-T(.16)*32)
S['step']=nrm(step(),.6)
S['zip']=nrm(mx(.62,*[(i*.045,(.5+.5*i/12)*flt(nz(.03),2500+i*200,9000)*np.exp(-T(.03)*120)) for i in range(13)]),.5)
S['pop']=nrm(np.sin(2*np.pi*(420*T(.12)+1700*T(.12)**2))*np.exp(-T(.12)*34),.45); S['tick']=nrm(clack(2300,.05),.4)
S['rub']=nrm(np.concatenate([sweep(.2,1400,2600,.6,.5),np.zeros(int(.05*SR)),sweep(.2,2600,1500,.6,.5)]),.4)
S['riser']=nrm(sweep(1.5,250,5200,.45,.97)+.35*np.sin(2*np.pi*np.cumsum(110*2**(T(1.5)/1.5*2))/SR)*(T(1.5)/1.5)**2,.6)
S['flip']=nrm(rev(mx(1.2,(0,sweep(.5,4200,300,.6,.75)[::-1]*.8),(.34,1.6*np.sin(2*np.pi*(46*T(.8)+20*np.exp(-T(.8)*12)))*np.exp(-T(.8)*4))),1.2,.25),.9)
def crowd(d,lo,hi,sd): 
    r=np.random.RandomState(sd); x=np.zeros(int(d*SR))
    for c,g in[(420,1),(760,.8),(1250,.55),(2300,.3)]: m=np.interp(np.arange(len(x)),np.linspace(0,len(x),int(d*7)+2),.55+.45*r.rand(int(d*7)+2)); x+=g*flt(r.randn(len(x)),c*lo,c*hi)*m
    return x
t=T(3.2); S['cheer']=nrm(rev(crowd(3.2,.7,1.5,3)*np.minimum(1,t/.16)*np.exp(-np.maximum(0,t-.7)*1.15),1.2,.3),.85)
t=T(1.5); S['gasp']=nrm(rev(crowd(1.5,.75,1.3,9)*np.minimum(1,t/.1)*np.exp(-np.maximum(0,t-.2)*3.4),1,.3),.6)
c=crowd(9,.7,1.5,5); f=int(1.5*SR); c[:f]=c[:f]*np.linspace(0,1,f)+c[-f:]*np.linspace(1,0,f); S['crowd']=nrm(c[:-f],.4)
w=flt(nz(7),200,900); w=w*np.interp(np.arange(len(w)),np.linspace(0,len(w),20),.6+.4*rs.rand(20)); f=int(1.2*SR); w[:f]=w[:f]*np.linspace(0,1,f)+w[-f:]*np.linspace(1,0,f); S['wind']=nrm(w[:-f],.45)
for k,x in S.items(): save('sfx_'+k,x,'112k')
# ---------- music: 112 bpm, D minor, tight percussion, plucked bass, wide pads. 32 bars.
bpm=112; bt=60/bpm; bars=32; N=int(bars*4*bt*SR)+SR*3; mL=np.zeros(N);mR=np.zeros(N)
hz=lambda m:440*2**((m-69)/12)
def put(at,x,g=1,p=0): i=int(at*SR); n=min(len(x),N-i); mL[i:i+n]+=x[:n]*g*(1-max(0,p)); mR[i:i+n]+=x[:n]*g*(1+min(0,p))
def saw(f,d,det=0): t=T(d); return sum(np.sin(2*np.pi*f*(1+det)*k*t)/k for k in range(1,int(min(18,9000/f))+1))
def pluck(m,d=.32,b=1800): x=saw(hz(m),d)+saw(hz(m),d,.004); t=T(d); return flt(x,None,b)*np.minimum(1,t/.004)*np.exp(-t*9)
def pad(ns,d,b=1300): x=sum(saw(hz(m),d,q) for m in ns for q in(-.0035,.0035)); t=T(d); return flt(x,140,b)*np.minimum(1,t/.35)*np.minimum(1,(d-t)/.4)
def bass(m,d): t=T(d); return (np.sin(2*np.pi*hz(m)*t)+.35*flt(saw(hz(m),d),None,420))*np.minimum(1,t/.006)*np.minimum(1,(d-t)/.03)
t=T(.34); kick=np.sin(2*np.pi*(46*t+34*(1-np.exp(-t*34))/34*3.2))*np.exp(-t*10)+.25*flt(nz(.34),1500,6000)*np.exp(-t*220)
t=T(.24); clap=flt(nz(.24),900,6500)*(np.exp(-t*24)+.6*np.exp(-np.abs(t-.012)*300)); t=T(.05); hat=flt(nz(.05),7500)*np.exp(-t*95); t=T(.2); ohat=flt(nz(.2),6800)*np.exp(-t*22)
CH=[[50,57,62,65],[46,53,62,65],[53,60,65,69],[48,55,64,67]]; RT=[38,34,41,36]
for b in range(bars):
    c=b//1%4 if True else 0; c=(b//2)%4; at=b*4*bt; brk=b in(8,9,10,11) ; drop=b in(18,19); hot=b>=20
    put(at,pad(CH[c],4*bt,900 if brk else 1500 if not hot else 2100),.020,0); 
    for q in range(8):
        if not brk or q in(0,3,6): put(at+q*bt/2,bass(RT[c]+(12 if q in(3,6) and hot else 0),bt*.42),.17 if not drop else .09)
    ar=[0,1,2,3,2,1,3,2,0,2,1,3,2,3,1,2]
    for q in range(16):
        if (b>=2 and not drop) or brk: put(at+q*bt/4,pluck(CH[c][ar[q]]+12,.3,1300 if brk else 2300+600*hot),.034*(1 if q%4 else 1.3),.5 if q%2 else -.5)
    if not brk and not drop:
        for q in range(4): put(at+q*bt,kick,.62 if q in(0,2) or b>=4 else .0)
        if b>=2:
            for q in(1,3): put(at+q*bt,clap,.17)
        for q in range(8 if b<4 else 16): put(at+q*(bt/2 if b<4 else bt/4),hat,.10*(1 if q%2==0 else .55),.25 if q%2 else -.2)
        if b%2: put(at+3.5*bt,ohat,.09)
    if drop and b==18: put(at,kick,.7)
sd=np.ones(N)
for b in range(bars):
    if b in(8,9,10,11,18,19): continue
    for q in range(4): i=int((b*4+q)*bt*SR); n=int(.2*SR); sd[i:i+n]=np.minimum(sd[i:i+n],.62+.38*np.linspace(0,1,n))
st=np.stack([rev(mL,1.6,.1)[:N],rev(mR,1.6,.1)[:N]],1)*sd[:,None]; st=np.tanh(st*1.5)/1.5; save('music',st/np.abs(st).max()*.85,'160k')
json.dump(lines,open(SITE+'lines.json','w'),indent=0); print(f'{len(lines)} lines, {sum(l["d"] for l in lines):.1f} s of voice -> {OUT}')
