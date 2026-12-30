from lib import *
import random,itertools
G=files(16);O=G[0][1]['logic-samples.json'];print({k:(v if not hasattr(v,'__len__') else len(v)) for k,v in O.items()})
ms=[()]+[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
mv=lambda x:sum(all(x>>i&1 for i in m)<<k for k,m in enumerate(ms))
V=[mv(x) for x in range(256)];ex=O['examples'];F=[]
for j in range(8):
    best=(999,)
    for _ in range(400):
        piv={}
        for x,y in random.sample(ex,len(ex)):
            r=V[x]|(y>>j&1)<<37
            while r&((1<<37)-1):
                h=(r&((1<<37)-1)).bit_length()-1
                if h in piv:r^=piv[h]
                else:piv[h]=r;break
            if len(piv)==37:break
        s=0
        for h in range(37):
            r=piv[h]
            if (r>>37&1)^(bin(r&((1<<h)-1)&s).count('1')&1):s|=1<<h
        e=sum((bin(V[x]&s).count('1')^(y>>j))&1 for x,y in ex)
        best=min(best,(e,s))
    F.append(best);print(best[0],end=' ')
T=[sum((bin(V[x]&s).count('1')&1)<<j for j,(_,s) in enumerate(F)) for x in range(256)];print(len(set(T)))
ck=next(k for k in O if k.endswith('text') or 'cipher' in k);b=bytes(T.index(v) for v in O[ck]);print(b,zlib.crc32(b)==O['crc32'])
a1=b.decode()+'|'+bytes(T).hex()
O=G[1][1]['observations.json'];p=O['p'];M={}
for l in sorted({q[0] for q in O['probes']}):
    L=[q[1:] for q in O['probes'] if q[0]==l];best=(99,)
    for (x,y),(u,v) in itertools.combinations(L,2):
        a=(y-v)*pow(x-u,-1,p)%p;b=(y-a*x)%p;best=min(best,(sum((a*x+b-y)%p!=0 for x,y in L),a,b))
    M[l]=best
print(M);s=O['terminal']
for l in reversed(O['program']):_,a,b=M[l];s=(s-b)*pow(a,-1,p)%p
a2=str(s);print(a2,chk(a2,O))
nxt(16,[a1,a2])
