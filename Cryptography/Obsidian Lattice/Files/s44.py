from chain import *; from util import *
import collections
A,B=load(44)['cryptograms']
o=obs(A)['observations.json'];p=o['p'];G=collections.defaultdict(list)
for l,x,y in o['probes']: G[l].append((x,y))
M={}
for l,L in G.items():
    best=max((sum((a*x+b-y)%p==0 for x,y in L),a,b) for (u,v),(w,z) in itertools.combinations(L,2) if u!=w for a in [(v-z)*pow(u-w,-1,p)%p] for b in [(v-a*u)%p])
    M[l]=best[1:];print(l,best[0],len(L))
s=o['terminal']
for ch in reversed(o['program']): a,b=M[ch];s=(s-b)*pow(a,-1,p)%p
a1=str(s);print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['observations.json'];p=257;P=o['probes'];INF=257
def mob(m,x):
    a,b,c,d=m
    if x==INF: return a*pow(c,-1,p)%p if c%p else INF
    den=(c*x+d)%p
    return (a*x+b)*pow(den,-1,p)%p if den else INF
def row(x,y):
    if x==INF: return [1,0,0,0] if y==INF and False else ([0,0,1,0] if y==INF else [1,0,-y,0])
    if y==INF: return [0,0,x,1]
    return [x,1,-x*y%p,-y%p]
while True:
    K=kernel([row(*q) for q in random.sample(P,3)],p)
    if len(K)!=1: continue
    m=K[0]
    if (m[0]*m[3]-m[1]*m[2])%p and sum(mob(m,x)==y for x,y in P)>=len(P)-9: break
a,b,c,d=m;inv=(d,-b%p,-c%p,a)
a2=bytes(v for v in (mob(inv,y) for y in o['target'])).rstrip(b'\0').decode();print(a2,sha(a2)==o['answer_sha256'])
submit(44,[a1,a2])
