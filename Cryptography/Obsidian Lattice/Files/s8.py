from chain import *; from util import *
import io,zlib,collections
import numpy as np
from PIL import Image
A,B=load(8)['cryptograms']
o=obs(A);card=o['plate-card.json']
def img(n): return np.array(Image.open(io.BytesIO(base64.b64decode(o[n]))).convert('RGB'))[:,:,::-1].astype(int)
frames=[]
for k in range(4):
    R=img(f'plate-{k}-reference.bmp');X=img(f'plate-{k}-exposed.bmp');H,W,_=R.shape
    P=[set(map(tuple,np.argwhere((R==col).all(axis=2))[:,::-1].tolist())) for col in card['fiducial_bgr']]
    got=[]
    for o0 in P[0]:
        for p1 in P[1]:
            u=(p1[0]-o0[0],p1[1]-o0[1])
            if (u[0]==0)==(u[1]==0): continue
            for v in ((-u[1],u[0]),(u[1],-u[0])):
                if (o0[0]+v[0],o0[1]+v[1]) not in P[2]: continue
                pos=lambda x,y:(o0[0]+x*u[0]+y*v[0],o0[1]+x*u[1]+y*v[1])
                if not all(0<=a<W and 0<=b<H for a,b in (pos(0,0),pos(15,0),pos(0,15),pos(15,15))): continue
                for c in range(3):
                    bits=[]
                    for y in range(1,16):
                        for x in range(1,16):
                            a,b=pos(x,y);ch=(x+2*y+c)%3
                            bits.append((X[b,a,ch]^R[b,a,ch])&1)
                    by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                    if by[1]==20 and by[0]<3 and zlib.crc32(by[:22])==int.from_bytes(by[22:26],'big'): got.append((by[0],by[2:22]))
    print(k,[len(p) for p in P],set(got));frames+=list(set(got))
a1=None
for t in itertools.permutations(frames,3):
    if [f[0] for f in t]==[0,1,2]:
        s=b''.join(f[1] for f in t)
        if zlib.crc32(s)==card['combined_crc32']: a1=s.decode()
print(a1)
L=obs(B)['left-register.json']['records'];rr=obs(B)['right-register.json'];cal=rr['calibration']
tr=[]
for j in range(5):
    best=max((c,i,s,off) for i in range(5) for s in (1,-1) for off,c in [collections.Counter(b[j]-s*a[i] for a,b in cal).most_common(1)[0]])
    print(best);tr.append(best[1:])
m={}
for l in L:
    t=[s*l['signature'][i]+off for i,s,off in tr]
    c=[r['id'] for r in rr['records'] if sum(a==b for a,b in zip(t,r['signature']))>=4]
    assert len(c)==1,c;m[l['id']]=c[0]
a2=','.join(f'{k}:{m[k]}' for k in sorted(m))
submit(8,[a1,a2])
