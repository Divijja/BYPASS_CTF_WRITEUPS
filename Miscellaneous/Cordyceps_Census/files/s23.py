import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
from functools import lru_cache
P=load(23)
d=P[0][2]['projection.json'];M=cp_model.CpModel();w=6
X=[M.NewIntVar(0,3,'') for _ in range(36)]
for r,t in enumerate(d['row_totals']): M.Add(sum(X[r*6:r*6+6])==t)
for c,t in enumerate(d['column_totals']): M.Add(sum(X[c::6])==t)
ok=[]
for m in d['measurements']:
    b=M.NewBoolVar('');e=sum(k*x for k,x in zip(m['mask'],X))
    M.Add(e==m['reading']).OnlyEnforceIf(b);M.Add(e!=m['reading']).OnlyEnforceIf(b.Not());ok.append(b)
M.Add(sum(ok)==len(ok)-int(d['faults']))
S=cp_model.CpSolver();S.parameters.num_workers=8;assert S.Solve(M) in(2,4)
a1=''.join(str(S.Value(x)) for x in X)+'|'+','.join(sorted(m['id'] for m,b in zip(d['measurements'],ok) if not S.Value(b)))
d=P[1][2]['itinerary.json'];C=d['costs'];n=len(C);pre=[0]*n
for a,b in d['precedence']: pre[b]|=1<<a
@lru_cache(None)
def f(u,m):
    if m==(1<<n)-1: return (0,()) if u==n-1 else (10**12,())
    best=(10**12,())
    for v in range(n):
        if not m>>v&1 and C[u][v] is not None and pre[v]&~m==0 and (v!=n-1 or m|1<<v==(1<<n)-1):
            c,p=f(v,m|1<<v);t=(c+C[u][v],(v,)+p)
            best=min(best,t)
    return best
c,p=f(0,1);a2='%d|0,'%c+','.join(map(str,p))
print(a1,a2);open('a23.txt','w').write(a1+'\n'+a2)
