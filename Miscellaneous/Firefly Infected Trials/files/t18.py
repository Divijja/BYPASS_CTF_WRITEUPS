from t0 import *
import itertools
from functools import lru_cache
x=data(18);n=x['vertices'];C=x['diagonal_cost']
diag=lambda i,j:abs(i-j) not in(1,n-1)
@lru_cache(None)
def f(i,j):
    if j-i<2:return (0,())
    best=None
    for k in range(i+1,j):
        a,b=f(i,k),f(k,j);c=a[0]+b[0];E=list(a[1]+b[1])
        for u,v in((i,k),(k,j)):
            if v-u>1 and diag(u,v):c+=C[u][v];E.append((u,v))
        cand=(c,tuple(sorted(E)))
        if best is None or cand<best:best=cand
    return best
c,E=f(0,n-1);assert len(E)==n-3
a1=f"{c}|"+','.join(f'{i}-{j}' for i,j in E)
y=data(18,1);N=y['vertices'];best=None
for comb in itertools.combinations(range(1,N),y['left_size']-1):
    S=(0,)+comb;m=0
    for v in S:m|=1<<v
    if any(sum(m>>v&1 for v in q['vertices'])!=q['left_count'] for q in y['quotas']):continue
    cost=sum(w for u,v,w in y['edges'] if (m>>u^m>>v)&1)
    if best is None or (cost,S)<best:best=(cost,S)
answer(18,[a1,f"{best[0]}|{','.join(map(str,best[1]))}"])
