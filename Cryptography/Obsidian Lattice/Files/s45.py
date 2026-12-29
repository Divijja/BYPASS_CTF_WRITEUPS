from chain import *; from util import *
from functools import lru_cache
A,B=load(45)['cryptograms']
o=obs(A)['seating.json'];n=o['names'];sols=[]
def ok(c,P):
    a=P[c['a']];b=P[c['b']];k=c['kind'];v=c['value'];d=abs(a-b)
    if k=='distance': return d==v
    if k=='before': return (a<b)==bool(v) if v in(0,1) and False else a<b
    if k=='parity': return d%2==v
    if k=='gap': return d>=v
    raise Exception(k)
print({(c['kind'],c['value']) for c in o['constraints']})
for p in itertools.permutations(range(10)):
    P=dict(zip(n,p))
    if all(ok(c,P) for c in o['constraints']): sols.append(','.join(sorted(n,key=P.get)))
print(len(sols),sols[:3])
o=obs(B)['polygon.json'];N=o['vertices'];C=o['diagonal_cost']
def cost(i,j): return 0 if j-i==1 or (i==0 and j==N-1) else C[i][j]
@lru_cache(None)
def T(i,j):
    if j-i<2: return (0,())
    best=None
    for k in range(i+1,j):
        l=T(i,k);r=T(k,j);e=[x for x in ((i,k),(k,j)) if x[1]-x[0]>1 and not (x[0]==0 and x[1]==N-1)]
        c=(l[0]+r[0]+sum(C[a][b] for a,b in e),tuple(sorted(l[1]+r[1]+tuple(e))))
        if best is None or c<best: best=c
    return best
c,d=T(0,N-1);print(len(d),N-3)
a2=f'{c}|'+','.join(f'{i}-{j}' for i,j in d)
if len(sols)==1: submit(45,[sols[0],a2])
