import sys;sys.path.insert(0,'.')
from lib import *
P=load(9)
D=P[0][2];G=collections.defaultdict(list)
for k,v in D.items():
    if k.endswith('.bin'):
        G[v[:10]].append((k.split('/')[-1][:-4],v[10],struct.unpack('>20H',v[11:])))
chunks={};bad=[]
for tag,S in G.items():
    for sub in itertools.combinations(S,8):
        A=[[pow(x,i,257) for i in range(8)] for _,x,_ in sub]
        co0=solve_mod(A,[s[2][0] for s in sub],257)
        agree=sum(sum(c*pow(x,i,257) for i,c in enumerate(co0))%257==v[0] for _,x,v in S)
        if agree<len(S)-2: continue
        co=[solve_mod(A,[s[2][j] for s in sub],257) for j in range(20)]
        wrong=[n for n,x,v in S if any(sum(c*pow(x,i,257) for i,c in enumerate(co[j]))%257!=v[j] for j in range(20))]
        if len(wrong)!=2: continue
        data=bytes(co[j][i] for i in range(8) for j in range(20))
        L=data[1]
        if zlib.crc32(data[:2+L])!=struct.unpack('>I',data[2+L:6+L])[0]: continue
        chunks[data[0]]=data[2:2+L].decode(); bad+=wrong; break
    else: raise Exception(('fail',tag,len(S)))
a1=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
assert sorted(chunks)==list(range(len(chunks)))
d=P[1][2]['polygon.json'];n=d['vertices'];C=d['diagonal_cost']
from functools import lru_cache
@lru_cache(None)
def f(i,j):
    if j-i<2: return (0,())
    best=None
    for k in range(i+1,j):
        a,b=f(i,k),f(k,j);c=a[0]+b[0];s=a[1]+b[1]
        for u,v in((i,k),(k,j)):
            if v-u>1 and not(u==0 and v==n-1): c+=C[u][v]; s+=((u,v),)
        t=(c,tuple(sorted(s)))
        if best is None or t<best: best=t
    return best
c,s=f(0,n-1); assert len(s)==n-3
a2='%d|'%c+','.join('%d-%d'%e for e in s)
print(a1[:80]); open('a9.txt','w').write(a1+'\n'+a2)
