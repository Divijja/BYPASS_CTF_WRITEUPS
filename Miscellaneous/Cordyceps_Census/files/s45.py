import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np,random
from functools import lru_cache
P=load(45)
d=P[0][2]['samples.json'];R=d['rows'];y=np.array([r['output'] for r in R])
res=None
for it in range(3000):
    for i,j in itertools.combinations(range(int(d['features'])),2):
        X=np.array([[1]+r['features']+[r['features'][i]*r['features'][j]] for r in R])
        I=random.sample(range(len(R)),8)
        try: s=np.linalg.solve(X[I].astype(float),y[I])
        except: continue
        r=np.round(s).astype(int)
        if np.abs(s-r).max()<1e-6 and r[-1] and np.abs(r).max()<=int(d['bound']) and (X@r!=y).sum()==int(d['corrupt_rows']):
            res=(i,j,r,X@r!=y);break
    if res: break
i,j,r,bad=res
a1='%d,%d|'%(i,j)+','.join(map(str,r))+'|'+','.join(sorted(x['id'] for x,b in zip(R,bad) if b))
d=P[1][2]['cargo.json'];W=d['weights'];cap=int(d['capacity']);n=len(W)
inc=[0]*n
for a,b in d['incompatibilities']: inc[a]|=1<<b;inc[b]|=1<<a
ok=[]
def valid(m):
    s=0
    for i in range(n):
        if m>>i&1:
            s+=W[i]
            if inc[i]&m: return False
    return s<=cap
V=[m for m in range(1,1<<n) if valid(m)]
byl=collections.defaultdict(list)
for m in V: byl[(m&-m).bit_length()-1].append((tuple(i for i in range(n) if m>>i&1),m))
for l in byl.values(): l.sort()
@lru_cache(None)
def f(m):
    if not m: return (0,())
    low=(m&-m).bit_length()-1;best=(99,())
    for t,s in byl[low]:
        if s&m==s:
            c,v=f(m^s)
            if c+1<best[0]: best=(c+1,(t,)+v)
    return best
c,v=f((1<<n)-1)
a2='%d|'%c+';'.join(','.join(map(str,t)) for t in v)
print(a1,a2);open('a45.txt','w').write(a1+'\n'+a2)
