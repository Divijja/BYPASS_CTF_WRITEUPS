from chain import *; from util import *
A,B=load(47)['cryptograms']
o=obs(A)['observations.json'];p=o['p'];c=o['coefficients']
roots=[x for x in range(p) if peval(c,x,p)==0];a1=','.join(map(str,roots));print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['cargo.json'];W=o['weights'];cap=o['capacity'];n=len(W);inc={frozenset(x) for x in o['incompatibilities']}
valid=[m for m in range(1,1<<n) if sum(W[i] for i in range(n) if m>>i&1)<=cap and not any(all(m>>i&1 for i in e) for e in inc)]
bins=[tuple(i for i in range(n) if m>>i&1) for m in valid]
from functools import lru_cache
@lru_cache(None)
def best(rem):
    if not rem: return (0,())
    low=(rem&-rem).bit_length()-1;res=None
    for m,b in zip(valid,bins):
        if b[0]==low and m&rem==m:
            k,v=best(rem^m);cand=(k+1,(b,)+v)
            if res is None or cand<res: res=cand
    return res
k,v=best((1<<n)-1);a2=f'{k}|'+';'.join(','.join(map(str,b)) for b in v);print(a2)
submit(47,[a1,a2])
