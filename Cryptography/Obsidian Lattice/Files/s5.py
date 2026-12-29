from chain import *; from util import *
import struct
A,B=load(5)['cryptograms']
o=obs(A);card=o['card.json'];S=card['samples']
m=[]
for j in range(8):
    sc=max((sum(((s>>i)&1)^pol==((e>>j)&1) for s,e in S),i,pol) for i in range(8) for pol in (0,1))
    m.append(sc[1:])
assert len({i for i,_ in m})==8
planes=[]
for j in range(8):
    b=base64.b64decode(o[f'planes/{j}.rle']);bits=[]
    for k in range(0,len(b),5): bits+=[b[k]]*struct.unpack('<I',b[k+1:k+5])[0]
    planes.append(bits)
def rebuild(order):
    out=bytearray()
    for t in range(card['size']):
        x=0
        for j,(i,pol) in enumerate(m): x|=(planes[j][t]^pol)<<i
        out.append(x)
    return bytes(out)
out=rebuild(0);print({len(p) for p in planes},sha(out)==card['archive_sha256'])
a1=out[256:304].decode();print(a1)
L=obs(B)['loom.json'];w=L['width'];mask=(1<<w)-1
def F(x,r):
    l=((x<<1)|(x>>(w-1)))&mask; rt=(x>>1)|((x&1)<<(w-1)); o=0
    for n in range(8):
        if r>>n&1: o|=(l if n&4 else l^mask)&(x if n&2 else x^mask)&(rt if n&1 else rt^mask)
    return o
def rol(x,k): return ((x<<k)|(x>>(w-k)))&mask
def ror(x,k): return rol(x,(w-k)%w)
sols=[]
for r in range(256):
    res=[]
    for c in L['calibration']:
        a,b=c['initial']
        for _ in range(c['steps']): a,b=b,a^F(b,r)
        res.append((a,b,c['exported']))
    for k in range(w):
        for left in (True,False):
            f=rol if left else ror
            if left and sum([f(a,k),f(b,k)]==e for a,b,e in res)>=len(res)-3: sols.append((r,k,sum([f(a,k),f(b,k)]==e for a,b,e in res)))
print(sols,len(L['calibration']),L.keys())
r,k,_=max(sols,key=lambda s:s[2])
a,b=[ror(v,k) for v in L['exported_terminal']]
for _ in range(L['main_steps']): a,b=b^F(a,r),a
a2=f"{r},{k},{a},{b}";print(a2)
submit(5,[a1,a2])
