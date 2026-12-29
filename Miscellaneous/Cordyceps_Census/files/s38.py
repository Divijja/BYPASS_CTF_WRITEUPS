import sys;sys.path.insert(0,'.')
from lib import *
import random
P=load(38)
d=P[0][2]['observations.json'];C=d['constraints'];nodes=sorted({c[0] for c in C}|{c[1] for c in C})
for it in range(100000):
    E=C[:];random.shuffle(E);par={v:(v,0) for v in nodes}
    def find(v):
        if par[v][0]==v: return v,0
        r,w=find(par[v][0]);par[v]=(r,w+par[v][1]);return par[v]
    for a,b,o in E:
        ra,wa=find(a);rb,wb=find(b)
        if ra!=rb: par[rb]=(ra,wa+o-wb)
    pos={v:find(v)[1] for v in nodes}
    if sum(pos[b]-pos[a]!=o for a,b,o in C)==6: break
order=sorted(nodes,key=pos.get)
for o in(order,order[::-1]):
    a1=','.join(o)
    if hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']: break
else: raise Exception
d=P[1][2]['observations.json'];F={};G={}
for x,y in d['probes']:
    L,R,L2,R2=x>>4,x&15,y>>4,y&15
    assert F.setdefault(R,L^L2)==L^L2 and G.setdefault(L2,R^R2)==R^R2
out=bytearray()
for y in d['target']:
    L2,R2=y>>4,y&15;R=R2^G[L2];out.append((L2^F[R])<<4|R)
assert hashlib.sha256(out).hexdigest()==d['answer_sha256']
open('a38.txt','w').write(a1+'\n'+out.decode());print('ok')
