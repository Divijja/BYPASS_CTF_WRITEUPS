from chain import *; from util import *
import collections
A,B=load(51)['cryptograms']
L=obs(A)['left-register.json']['records'];rr=obs(A)['right-register.json'];cal=rr['calibration']
tr=[]
for j in range(5):
    best=max((c,i,s,off) for i in range(5) for s in (1,-1) for off,c in [collections.Counter(b[j]-s*a[i] for a,b in cal).most_common(1)[0]])
    print(best);tr.append(best[1:])
m={}
for l in L:
    t=[s*l['signature'][i]+off for i,s,off in tr]
    c=[r['id'] for r in rr['records'] if sum(a==b for a,b in zip(t,r['signature']))>=4]
    assert len(c)==1,c;m[l['id']]=c[0]
a1=','.join(f'{k}:{m[k]}' for k in sorted(m))
o=obs(B)['observations.json'];p=o['p'];G=collections.defaultdict(list)
for l,x,y in o['probes']: G[l].append((x,y))
M={}
for l,L in G.items():
    best=max((sum((a*x+b-y)%p==0 for x,y in L),a,b) for (u,v),(w,z) in itertools.combinations(L,2) if u!=w for a in [(v-z)*pow(u-w,-1,p)%p] for b in [(v-a*u)%p])
    M[l]=best[1:];print(l,best[0],len(L))
s=o['terminal']
for ch in reversed(o['program']): a,b=M[ch];s=(s-b)*pow(a,-1,p)%p
a2=str(s);print(a2,sha(a2)==o['answer_sha256'])
submit(51,[a1,a2])
