from chain import *; from util import *
import zlib
from sympy.ntheory import sqrt_mod
A,B=load(12)['cryptograms']
o=obs(A);card=o['card.json'];G={}
for k,v in o.items():
    if k=='card.json':continue
    b=base64.b64decode(v)
    if zlib.crc32(b[:-4])!=int.from_bytes(b[-4:],'big'): continue
    G.setdefault(int.from_bytes(b[:2],'big'),{})[b[2]]=b[3:-4]
out=b''
for s in sorted(G):
    L=G[s]
    miss=[i for i in range(7) if i not in L]
    if miss and miss[0]<6:
        x=bytearray(card['block_bytes'])
        for d in L.values():
            for i,c in enumerate(d): x[i]^=c
        L[miss[0]]=bytes(x)
    out+=b''.join(L[i] for i in range(6))
for o_ in (out.rstrip(b'\0'),out[:card['size']]):
    if sha(o_)==card['archive_sha256']: a1=o_[256:304].decode();break
print(a1)
o=obs(B)['paired-shares.json'];p=o['modulus'];R=[r for r in o['rows'] if r['unordered_pair']]
S=bw([(r['x'],sum(r['unordered_pair'])%p) for r in R],7,9,p)
P=bw([(r['x'],r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in R],14,9,p)
s,bad=S;pr=P[0];print(len(bad),len(P[1]))
D=[0]*15
for i in range(8):
    for j in range(8): D[i+j]+=s[i]*s[j]
D=[(D[i]-4*pr[i])%p for i in range(15)]
r=[0]*8;r[7]=sqrt_mod(D[14],p)
for i in range(6,-1,-1):
    t=D[i+7]-sum(r[j]*r[i+7-j] for j in range(i+1,7))
    r[i]=t*pow(2*r[7],-1,p)%p
h=(p+1)//2
X=[(a+b)*h%p for a,b in zip(s,r)];Y=[(a-b)*h%p for a,b in zip(s,r)]
lo,hi=sorted([X,Y])
a2='|'.join(','.join(map(str,v)) for v in (lo,hi,sorted(R[i]['x'] for i in bad)));print(a2)
submit(12,[a1,a2])
