from lib import *
import itertools,numpy as np
G=files(4);O=G[0][1]['observations.json'];pr=O['probes'];n=len(pr);print(n)
bt=lambda v:np.array([[x>>i&1 for i in range(32)] for x in v])
X=bt([p[0] for p in pr]);Y=bt([p[1] for p in pr])
# out0^outj = x_a^x_b^c : get (a,b) sets
prs=[(a,b) for a in range(32) for b in range(a)]
XP=np.array([X[:,a]^X[:,b] for a,b in prs])
res=[]
for j in range(1,32):
    e=(XP^(Y[:,0]^Y[:,j])).sum(1);e2=np.minimum(e,n-e);k=int(e2.argmin());res.append((set(prs[k]),int(e[k]>n/2),int(e2[k])))
print([r[2] for r in res]);a0=set.intersection(*[r[0] for r in res]);print(a0);a0=min(a0)
p=[a0]+[min(r[0]-{a0}) for r in res];c=np.array([0]+[r[1] for r in res]);print(sorted(p)==list(range(32)))
Z=Y^X[:,p]^c;m=(Z.sum(1)>16).astype(int);print('faults',int((Z!=m[:,None]).sum()))
A=[[*map(int,X[i]),1,int(m[i])] for i in range(n)]
def gauss(A,w):
    r=0
    for k in range(w):
        q=next((i for i in range(r,len(A)) if A[i][k]),None)
        if q is None:print('free',k);continue
        A[r],A[q]=A[q],A[r]
        for i in range(len(A)):
            if i!=r and A[i][k]:A[i]=[u^v for u,v in zip(A[i],A[r])]
        r+=1
    return A,r
A,r=gauss(A,33);print('incons',any(q[33] for q in A[r:]));L=[q[33] for q in A[:33]]
ms=b''
for y in O['target']:
    M=[[(1 if i==p[j] else 0)^L[i] for i in range(32)]+[(y>>j&1)^int(c[j])^L[32]] for j in range(32)]
    M,r=gauss(M,32);ms+=sum(M[i][32]<<i for i in range(32)).to_bytes(4,'little')
print(ms,hashlib.sha256(ms).hexdigest()==O['answer_sha256'])
O=G[1][1]['observations.json'];print(O.keys())
cs=sorted({i[0] for t in O['probes'] for i in t[1]})
def st(r,m,a,b,c,s=1):
    if r[b]%m<r[c]%m:r[a]=r[a]+s*r[b]&255
    else:r[a]^=r[c]
a2=None
for q in itertools.permutations((3,5,7,11)):
    M=dict(zip(cs,q))
    for b,I,e in O['probes']:
        r=list(b)
        for o,x,y,z in I:st(r,M[o],x,y,z)
        if r!=e:break
    else:
        r=list(O['terminal'])
        for o,x,y,z in reversed(O['program']):st(r,M[o],x,y,z,-1)
        a2=bytes(r).hex();print(M,a2,hashlib.sha256(a2.encode()).hexdigest()==O['answer_sha256'])
nxt(4,[ms.decode(),a2])
