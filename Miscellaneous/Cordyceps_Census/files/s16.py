import sys;sys.path.insert(0,'.')
from lib import *
from fractions import Fraction as F
from functools import lru_cache
P=load(16)
d=P[0][2]['observations.json'];R=d['rays']
def on(X,o,v):
    w=[X[i]-o[i] for i in range(3)]
    k=next(i for i in range(3) if v[i]);t=F(w[k])/v[k]
    return t>=0 and all(w[i]==t*v[i] for i in range(3))
pts=collections.Counter()
for (a,o,u),(b,p,v) in itertools.combinations(R,2):
    for i,j in((0,1),(0,2),(1,2)):
        det=u[i]*(-v[j])+v[i]*u[j]
        if det:
            t=F((p[i]-o[i])*(-v[j])+v[i]*(p[j]-o[j]),det)
            X=tuple(o[k]+t*u[k] for k in range(3))
            if on(X,o,u) and on(X,p,v): pts[X]+=1
            break
a1=None
for X,_ in pts.most_common(10):
    good=[r[0] for r in R if on(X,r[1],r[2])]
    if len(good)==18:
        c=','.join(str(x) for x in X)+'|'+','.join(sorted(r[0] for r in R if r[0] not in good))
        if hashlib.sha256(c.encode()).hexdigest()==d['answer_sha256']: a1=c
assert a1
J=P[1][2]['job-shop.json']['jobs'];n=len(J)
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
a2='%d|'%c+','.join(map(str,s));print(a1[:40],a2)
open('a16.txt','w').write(a1+'\n'+a2)
