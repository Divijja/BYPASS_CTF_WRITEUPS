import json
from functools import lru_cache
exec(open('chain.py').read())
j=json.load(open('note14.json'))['evidence'][0]['json']
C=j['costs'];pre=j.get('precedence',j.get('precedence_pairs'));n=len(C)
need=[0]*n
for a,b in pre:need[b]|=1<<a
@lru_cache(None)
def f(u,m):
    if m==(1<<n)-1: return (0,(u,)) if u==n-1 else (10**9,())
    best=(10**9,())
    for v in range(n):
        if m>>v&1 or C[u][v] is None or need[v]&m!=need[v]:continue
        if v==n-1 and m|1<<v!=(1<<n)-1:continue
        c,p=f(v,m|1<<v)
        best=min(best,(c+C[u][v],(u,)+p))
    return best
assert need[0]==0
c,p=f(0,1)
a='%d|'%c+','.join(map(str,p));print(a)
json.dump(a,open('a14.json','w'))
unlock(15,a)
