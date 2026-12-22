"""Writes site/assets/{bowler,batter,fielder}.glb: python3 -I src/video/engine/tools/characters/export.py"""
import sys,pathlib; HERE=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(HERE)); SITE=HERE.parents[1]/'site'
from build import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import io
TX=A+'textures/'; OUT=str(SITE/'assets')+'/'
def whites(trim,num,name):
    im=Image.open(TX+'outfit_male_casualsuit01_dye.jpg').convert('L'); a=np.asarray(im).astype('f4')/255; H,Wd=a.shape
    lo=np.asarray(im.filter(ImageFilter.GaussianBlur(H/40))).astype('f4')/255
    d=np.clip(a/np.maximum(lo,.05),.72,1.12); g=np.clip(.95+(d-1)*.5,.66,.98)
    # trouser islands get the same clean white; belt / dark seams are lifted
    rgb=np.stack([g,g*.988,g*.955],-1); im2=Image.fromarray((rgb*255).astype('u1')); return im2.resize((1024,1024),Image.LANCZOS)
def jpg(im,q=88): b=io.BytesIO(); im.convert('RGB').save(b,'JPEG',quality=q); return b.getvalue(),'image/jpeg'
def png(im): b=io.BytesIO(); im.save(b,'PNG'); return b.getvalue(),'image/png'
class GLB:
    def __init__(s): s.b=bytearray(); s.v=[];s.a=[];s.im=[];s.tx=[];s.mt=[];s.pr=[]
    def view(s,by,t=None):
        while len(s.b)%4: s.b+=b'\0'
        d={'buffer':0,'byteOffset':len(s.b),'byteLength':len(by)}; 
        if t: d['target']=t
        s.b+=by; s.v.append(d); return len(s.v)-1
    def acc(s,x,ct,ty,t=None,mm=False):
        d={'bufferView':s.view(x.tobytes(),t),'componentType':ct,'count':len(x),'type':ty}
        if mm: d['min']=x.min(0).tolist(); d['max']=x.max(0).tolist()
        s.a.append(d); return len(s.a)-1
    def tex(s,by): s.im.append({'bufferView':s.view(by[0]),'mimeType':by[1]}); s.tx.append({'source':len(s.im)-1,'sampler':0}); return len(s.tx)-1
def character(path,V,parts,morphs=None):
    """parts: list of (name, mesh, dict(tex, normal, color, rough, alpha, double))"""
    g=GLB(); J=joints(V); fy=V[:13380,1].min(); y0=fy-.12
    tf=lambda P:(P-np.array([0,y0,0]))*.1
    meshes=[];nodes=[]
    for n,(k,p,_,_) in enumerate(SK):
        j=tf(J[k]); pj=tf(J[p]) if p else np.zeros(3); nodes.append({'name':k.replace('.','_'),'translation':(j-pj).tolist()})
    for k,p,_,_ in SK:
        if p: nodes[RI[p]].setdefault('children',[]).append(RI[k])
    ib=np.tile(np.eye(4,dtype='f4'),(len(SK),1,1))
    for n,(k,*_) in enumerate(SK): ib[n,3,:3]=-tf(J[k])   # column-major
    ibm=g.acc(ib.reshape(len(SK),16),5126,'MAT4')
    for name,m,mat in parts:
        P=tf(m['P']).astype('f4'); wt=m['W']; ix=np.argsort(-wt,1)[:,:4]; w=np.take_along_axis(wt,ix,1); w/=w.sum(1,keepdims=True)
        at={'POSITION':g.acc(P,5126,'VEC3',34962,True),'NORMAL':g.acc(m['N'].astype('f4'),5126,'VEC3',34962),'TEXCOORD_0':g.acc(np.stack([m['UV'][:,0],1-m['UV'][:,1]],1).astype('f4'),5126,'VEC2',34962),'JOINTS_0':g.acc(ix.astype('u1'),5121,'VEC4',34962),'WEIGHTS_0':g.acc(w.astype('f4'),5126,'VEC4',34962)}
        pr={'attributes':at,'indices':g.acc(m['F'].astype('u2').reshape(-1),5123,'SCALAR',34963),'material':len(g.mt)}
        md={'name':name,'primitives':[pr]}
        if name in('body',) and morphs:
            pr['targets']=[{'POSITION':g.acc((d[m['src']]*.1).astype('f4'),5126,'VEC3',34962,True)} for _,d in morphs]; md['extras']={'targetNames':[k for k,_ in morphs]}; md['weights']=[0]*len(morphs)
        mt={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[*mat.get('color',(1,1,1)),1],'metallicFactor':0,'roughnessFactor':mat.get('rough',.8)},'doubleSided':mat.get('double',False)}
        if 'tex' in mat: mt['pbrMetallicRoughness']['baseColorTexture']={'index':g.tex(mat['tex'])}
        if 'normal' in mat: mt['normalTexture']={'index':g.tex(mat['normal'])}
        if mat.get('alpha'): mt['alphaMode']='MASK'; mt['alphaCutoff']=.45
        g.mt.append(mt); meshes.append(md); nodes.append({'name':'m_'+name,'mesh':len(meshes)-1,'skin':0})
    root=len(nodes); nodes.append({'name':'player','children':[0]+list(range(len(SK),root))})
    while len(g.b)%4: g.b+=b'\0'
    js={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[root]}],'nodes':nodes,'meshes':meshes,'skins':[{'inverseBindMatrices':ibm,'joints':list(range(len(SK))),'skeleton':0}],'materials':g.mt,'textures':g.tx,'images':g.im,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'accessors':g.a,'bufferViews':g.v,'buffers':[{'byteLength':len(g.b)}]}
    j=json.dumps(js,separators=(',',':')).encode(); j+=b' '*(-len(j)%4)
    open(OUT+path,'wb').write(b'glTF'+struct.pack('<II',2,28+len(j)+len(g.b))+struct.pack('<I',len(j))+b'JSON'+j+struct.pack('<I',len(g.b))+b'BIN\0'+bytes(g.b)); print(path,round((28+len(j)+len(g.b))/1e6,2),'MB',{n:len(m['P']) for n,m,_ in parts})
def player(path,race,skin,hair,brow='eyebrow004',tint=(1,1,1),muscle=.6,height=.12,extra={},trim=(24,40,90)):
    V=human(race,muscle,height,extra); r=max(race,key=race.get) if isinstance(race,dict) else race
    def mo(l):
        d=np.zeros_like(V)
        for n,w in l: i,x=target(f'expression/units/{r}/{n}'); np.add.at(d,i,x*w)
        return d
    M=[('blink',mo([('eye-left-closure',1),('eye-right-closure',1)])),('smile',mo([('mouth-corner-puller',1),('mouth-upward-retraction',.4)])),('open',mo([('mouth-open',1)])),('effort',mo([('eyebrows-left-down',1),('eyebrows-right-down',1),('mouth-retraction',.8),('mouth-parling',.8),('eye-left-slit',.5),('eye-right-slit',.5)])),('brows',mo([('eyebrows-left-up',1),('eyebrows-right-up',1),('eye-left-opened-up',.6),('eye-right-opened-up',.6)]))]
    o=proxy(item('outfits','male_casualsuit01')['file'],V); s=proxy(item('shoes','shoes05')['file'],V)
    # tuck the body under the shirt so skin never pokes through
    tuck=sum(W[:,RI[k]] for k in RN if k.split('.')[0] in('chest','spine1','spine2','hips','uparm','clav','thigh','calf','loarm')); vn=normals(V,np.concatenate([FQ[:,[0,1,2]],FQ[:,[0,2,3]]])); sh=np.clip((tuck-.75)*4,0,1); sh*=np.clip((V[:,1]*-1+joints(V)['neck'][1]+.1)/.35,0,1); Vb=V-vn*sh[:,None]*.13
    b=body(Vb,[*o['del'],*s['del']]); 
    sk=Image.open(TX+skin).convert('RGB').resize((1024,1024),Image.LANCZOS)
    parts=[('body',b,dict(tex=jpg(sk,90),rough=.55,color=tint)),
     ('kit',o,dict(tex=jpg(whites(trim,0,'')),normal=jpg(Image.open(TX+'outfit_male_casualsuit01_normal.jpg').resize((1024,1024),Image.LANCZOS),90),rough=.85,double=True)),
     ('shoes',s,dict(tex=jpg(Image.eval(Image.open(TX+'outfit_shoes05.jpg').convert('L').resize((512,512)),lambda x:min(250,int(196+x*.25)))),rough=.6)),
     ('eyes',proxy(CAT['eyeMesh'],V),dict(tex=png(Image.open(TX+'eyes_brown.png').convert('RGBA').resize((256,256))),rough=.12,alpha=True)),
     ('brows',proxy(item('eyebrows',brow)['file'],V),dict(tex=png(Image.open(TX+item('eyebrows',brow)['material']['diffuse']).convert('RGBA').resize((256,256))),color=(.2,.15,.12),alpha=True,double=True)),
     ('lashes',proxy(item('eyelashes','eyelashes01')['file'],V),dict(tex=png(Image.open(TX+'eyelashes_eyelashes01.png').convert('RGBA').resize((256,256))),color=(.05,.05,.05),alpha=True,double=True))]
    if hair:
        h=item('hair',hair); parts.append(('hair',proxy(h['file'],V),dict(tex=png(Image.open(TX+h['material']['diffuse']).convert('RGBA').resize((1024,1024))),color=(.32,.27,.25),rough=.5,alpha=True,double=True)))
    character(path,V,parts,M); return V
if __name__=='__main__':
    ls=sorted(os.listdir(TX)); print([x for x in ls if x.startswith('eyes_')])
    S='skin_young_asian_male.jpg'; I={'caucasian':.45,'african':.3,'asian':.25}
    player('bowler.glb',I,'skin_young_asian_male_bare.jpg','short04',tint=(.62,.47,.38),muscle=.7,height=.16)
    player('batter.glb',{'african':.3,'caucasian':.7},'skin_young_caucasian_male_bare.jpg','short01',tint=(.66,.5,.4),muscle=.75,height=.06)
    player('fielder.glb',{'african':.8,'caucasian':.2},'skin_young_african_male_bare.jpg',None,tint=(1.0,.95,.9),muscle=.6,height=.1)
