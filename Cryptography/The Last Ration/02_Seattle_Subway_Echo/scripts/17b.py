import sys;sys.path.insert(0,'.')
from el import *
from la import *
import base64
from functools import lru_cache
A,B=load(17);O=A['observations'];card=O[0]['json'];G={}
for o in O[1:]:
    d=base64.b64decode(o['base64']);h,q=d[:8],d[8:]
    for rv in 'AB':
        pt,od,n,c=struct.unpack('<BBHI',h) if rv=='A' else (lambda c,o,p,n:(p,o,n,c))(*struct.unpack('>IBBH',h))
        if n!=len(q) or n%2:continue
        k=(pt^(od*29))&255;r=bytes(v^k for v in q);cn,vl=(r[::2],r[1::2]) if rv=='A' else (r[1::2],r[::2])
        if 0 in cn:continue
        z=b'';l=0;t=bytearray()
        for a,b in zip(cn,vl):
            for _ in range(a):l^=b;t.append(l)
        if zlib.crc32(bytes(t))==c:G.setdefault((od,pt),{})[c]=bytes(t)
N=card['blocks'];print(sum(map(len,G.values())))
@lru_cache(None)
def cnt(i,c):
    if i==N:return int(c==card['terminal_crc32'])
    return sum(cnt(i+1,k) for k in G.get((i%8,c&255),{}))
print('chains',cnt(0,0));a1=None
def rec(i,c,acc):
    global a1
    if a1 is not None:return
    if i==N:
        z=b''.join(acc)
        if hashlib.sha256(z).hexdigest()==card['archive_sha256']:a1=z
        return
    for k,t in G.get((i%8,c&255),{}).items():
        if cnt(i+1,k):rec(i+1,k,acc+[t])
if cnt(0,0)<2000000:rec(0,0,[])
print(a1 and (len(a1),a1[:100]));print(B['specification'])
e=B['observations'][0]['json'];p=e['modulus'];d=7;E=e['bad_pairs']
W=[(r['x'],*r['unordered_pair']) for r in e['rows'] if r.get('unordered_pair')];print(len(W),e['rows'][:1])
S=bw([(x,(u+v)%p) for x,u,v in W],d+1,E,p)
if S is None:print('S fail')
Q=None
# product: 15 coeffs, erasures: known-good after sum decoding
gd=[(x,u,v) for x,u,v in W if (u+v)%p==ev(S,x,p)];print(len(gd))
Q,_=solve([[pow(x,i,p) for i in range(15)] for x,u,v in gd],[u*v%p for x,u,v in gd],p)
r=psqrt([(a-4*z)%p for a,z in zip(mul(S,S,p),Q)],p);r=(r+[0]*8)[:8];h=pow(2,-1,p)
f=sorted([[(a+z)*h%p for a,z in zip(S,r)],[(a-z)*h%p for a,z in zip(S,r)]])
bad=sorted(x for x,u,v in W if sorted((u,v))!=sorted(ev(k,x,p) for k in f));print(len(bad))
J=lambda v:','.join(map(str,v));a2=f'{J(f[0])}|{J(f[1])}|{J(bad)}'
a1=a1.decode()
json.dump([a1,a2],open('a17.json','w'));print(unlock(18,[a1,a2]) is not None);show(18)
