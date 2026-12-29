from ac import *; from sympy.ntheory.modular import crt
import itertools
C=folio(9)['cryptograms']
d=C[0]['observations'][0]['json'];P=[];V=[]
for p,s,pr,a,b,q,c in d['rows']:
    r=[v for v in range(p) if (v*v-s*v+pr)%p==0]
    r2=[v for v in r if (a*v*v+b*v-q)%p==0 and (v**3+3*v+5-c)%p==0]
    print(p,len(r),len(r2))
    P.append(p);V.append(r2 or r)
for combo in itertools.product(*V):
    N=int(crt(P,list(combo))[0])
    if N<2**105 and check(9,0,str(N)): break
d=C[1]['observations'][0]['json'];p=d['p'];F={}
for L in 'ABCDEFG':
    S=[(i,o) for l,i,o in d['probes'] if l==L];best=(0,)
    for (x1,y1),(x2,y2) in itertools.combinations(S,2):
        if x1==x2: continue
        g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
        k=sum((g*x+b-y)%p==0 for x,y in S)
        if k>best[0]: best=(k,g,b,len(S))
    print(L,best); F[L]=best[1:3]
v=d['terminal']
for L in reversed(d['program']):
    g,b=F[L];v=(v-b)*pow(g,-1,p)%p
check(9,1,str(v))
