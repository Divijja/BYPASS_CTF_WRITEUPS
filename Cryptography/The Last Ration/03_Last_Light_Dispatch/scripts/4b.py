import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import base64,numpy as np,itertools
A,B=load(4);a1='131112132111220212202023333110023301|H23,H27,H33,H52,H53,H56,H59'
g={o['name']:o for o in B['observations']};card=g['plate-card.json']['json']
def bmp(n):
    d=base64.b64decode(g[n]['base64']);off=int.from_bytes(d[10:14],'little');w=int.from_bytes(d[18:22],'little',signed=True);h=int.from_bytes(d[22:26],'little',signed=True)
    rs=(w*3+3)//4*4;a=np.frombuffer(d[off:off+rs*abs(h)],np.uint8).reshape(abs(h),rs)[:,:w*3].reshape(abs(h),w,3)
    return a if h<0 else a[::-1]
I={n:bmp(n).astype(int) for n in g if n.endswith('.bmp')};print({n:a.shape for n,a in I.items()})
refs=[n for n in I if 'reference' in n];exps=[n for n in I if 'exposed' in n];frames=[]
for rn in refs:
    R=I[rn];P=[[tuple(p) for p in np.argwhere((R==c).all(2))] for c in card['fiducial_bgr']];print(rn,[len(p) for p in P])
    for p0 in P[0]:
        for p1 in P[1]:
            v=(p1[0]-p0[0],p1[1]-p0[1])
            if (v[0]!=0)==(v[1]!=0):continue
            for p2 in P[2]:
                w=(p2[0]-p0[0],p2[1]-p0[1])
                if (w[0]!=0)==(w[1]!=0) or abs(sum(v))!=abs(sum(w)) or v[0]*w[0]+v[1]*w[1]:continue
                pts={(x,y):(p0[0]+x*v[0]+y*w[0],p0[1]+x*v[1]+y*w[1]) for x in range(16) for y in range(16)}
                if not all(0<=r<R.shape[0] and 0<=c<R.shape[1] for r,c in pts.values()):continue
                for en in exps:
                    E=I[en]
                    for cc in range(3):
                        bits=[(E[pts[x,y]][(x+2*y+cc)%3]^R[pts[x,y]][(x+2*y+cc)%3])&1 for y in range(1,16) for x in range(1,16)]
                        by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                        if zlib.crc32(by[:22])==int.from_bytes(by[22:26],'big') and by[1]==20:frames.append((by,rn,en,cc,p0,v,w))
for f in frames:print(f)
S=set()
for fs in itertools.permutations({f[0] for f in frames},3):
    if [f[0] for f in fs]==[0,1,2]:
        m=b''.join(f[2:22] for f in fs)
        for z in (m,b''.join(fs)):
            if zlib.crc32(z)==card['combined_crc32']:S.add(m.decode())
print(S);a2,=S
fin(4,a1,a2)
