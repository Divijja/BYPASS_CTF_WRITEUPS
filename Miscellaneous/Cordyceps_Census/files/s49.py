import sys;sys.path.insert(0,'.')
from lib import *
P=load(49)
from functools import lru_cache
J=P[0][2]['job-shop.json']['jobs'];n=len(J)
@lru_cache(None)
def f(idx,jr,mr):
    if all(i==len(J[j]) for j,i in enumerate(idx)): return (max(mr),())
    best=None
    for j,i in enumerate(idx):
        if i<len(J[j]):
            m,t=J[j][i];e=max(jr[j],mr[m])+t
            c,s=f(idx[:j]+(i+1,)+idx[j+1:],jr[:j]+(e,)+jr[j+1:],mr[:m]+(e,)+mr[m+1:])
            if best is None or c<best[0]: best=(c,(j,)+s)
    return best
c,s=f((0,)*n,(0,)*n,(0,)*3)
a1='%d|'%c+','.join(map(str,s));d=P[1][2]['observations.json'];B=d['bases']
def dig(v):
    o=[]
    for b in B: o.append(v%b);v//=b
    return o
pr=[(dig(a),b) for a,b in d['probes']]
perm=[]
for j in range(len(B)):
    c=[i for i in range(len(B)) if all(x[i]==y[j] for x,y in pr)];assert len(c)==1,c;perm+=c
x=[0]*len(B)
for j,i in enumerate(perm): x[i]=d['target'][j]
v,m=0,1
for b,g in zip(B,x): v+=g*m;m*=b
a2=str(v);assert hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256']
open('a49.txt','w').write(a1+'\n'+a2);print(a1,a2)
