"""Reads the CC0 MakeHuman data packs: base mesh, morph targets, clothes, hair, skeleton."""
import json,struct,gzip,numpy as np,os
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data/ara3d-data/package/assets/')
def pack(p):
    b=gzip.decompress(open(A+p,'rb').read()); n=struct.unpack('<I',b[4:8])[0]; h=json.loads(b[8:8+n]); o=8+n
    if o%4: o+=4-o%4
    T={'Uint32Array':'u4','Uint16Array':'u2','Uint8Array':'u1','Float32Array':'f4','Int16Array':'i2'}
    return h['meta'],{a['name']:np.frombuffer(b,T[a['type']],a['length'],o+a['offset']) for a in h['arrays']}
BM,B=pack('base.pack'); TM,T=pack('targets.pack')
BASE=B['positions'].reshape(-1,3).astype('f8')

def target(name):
    s,n,q=TM['targets'][name]; sl=slice(s,s+n)
    def ax(c):  # deltas of a 16-bit running value
        r=T[c+'lo'][sl].astype('i8')|(T[c+'hi'][sl].astype('i8')<<8); a=(np.cumsum(r)&0xffff).astype('u2').view('i2')*q
        return a
    return np.cumsum(T['idx'][sl].astype(int)),np.stack([ax('x'),ax('y'),ax('z')],1)
def morph(ws):
    v=BASE.copy()
    for n,w in ws.items():
        if w: i,d=target(n); np.add.at(v,i,d*w)
    return v
