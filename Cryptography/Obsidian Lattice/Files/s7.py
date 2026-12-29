from chain import *; from util import *
import collections
A,B=load(7)['cryptograms']
o=obs(A)['observations.json'];W=o['weights']
def half(lo,hi):
    for k in range(hi-lo+1):
        for c in itertools.combinations(range(lo,hi),k): yield k,sum(W[i] for i in c),sum((i+1)**3 for i in c),c
L=collections.defaultdict(list)
for k,s,q,c in half(0,17): L[k,s].append((q,c))
a1=None
for k,s,q,c in half(17,34):
    for q2,c2 in L.get((15-k,o['sum']-s),[]):
        if q+q2==o['check']: a1=','.join(map(str,c2+c))
print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['observations.json'];src={}
for start,rot,f in o['records']:
    r=rot%len(f);f=f[-r:]+f[:-r] if r else f
    for j,v in enumerate(f):
        assert src.setdefault((start+j)%101,v)==v
a2=','.join(str(src[i]) for i in o['indices']);print(a2,sha(a2)==o['answer_sha256'])
submit(7,[a1,a2])
