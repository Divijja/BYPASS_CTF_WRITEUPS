from ac import *; from lib import *; import struct
from sympy.ntheory import sqrt_mod
C=folio(11)['cryptograms']
d=C[0]['observations'][0]['json'];n=32
src=[];con=[]
for i in range(n):
    s=max((sum(((x>>k)&1)^b==((y>>i)&1) for x,y in d['probes']),k,b) for k in range(n) for b in (0,1))
    src.append(s[1]);con.append(s[2])
assert len(set(src))==n
out=b''
for y in d['target']:
    x=0
    for i in range(n): x|=(((y>>i)&1)^con[i])<<src[i]
    out+=struct.pack('<I',x)
print(out);check(11,0,out.rstrip(b'\0').decode())
d=C[1]['observations'][0]['json'];p=d['modulus']
R=[(r['x'],r['unordered_pair']) for r in d['rows'] if r['unordered_pair']]
S=bw([(x,(a+b)%p) for x,(a,b) in R],7,9,p);P=bw([(x,a*b%p) for x,(a,b) in R],14,9,p)
S=(S+[0]*8)[:8];P=(P+[0]*15)[:15]
Dl=[(a-4*b)%p for a,b in zip(pmul(S,S,p),P)]
low=next(i for i,v in enumerate(Dl) if v);h2=low//2
r0=sqrt_mod(Dl[low],p,True)[0];D=[0]*8;D[h2]=r0
for k in range(1,8-h2):
    acc=sum(D[h2+i]*D[h2+k-i] for i in range(1,k))
    D[h2+k]=(Dl[low+k]-acc)*pow(2*r0,-1,p)%p
assert pmul(D,D,p)==Dl
i2=pow(2,-1,p)
A=[(a+b)*i2%p for a,b in zip(S,D)];B=[(a-b)*i2%p for a,b in zip(S,D)]
A,B=sorted([A,B])
bad=sorted(x for x,(a,b) in R if sorted([a,b])!=sorted([peval(A,x,p),peval(B,x,p)]))
print(len(bad))
j=lambda v:','.join(map(str,v))
check(11,1,j(A)+'|'+j(B)+'|'+j(bad))
