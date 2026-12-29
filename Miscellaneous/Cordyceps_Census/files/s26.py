import sys;sys.path.insert(0,'.')
from lib import *
from fractions import Fraction as F
import random
P=load(26)
D=P[0][2];c=D['relative-control.json'];ties=c['ties'];scales=[int(s) for s in c['scales']] if isinstance(c['scales'][0],(int,str)) else c['scales']
known={'F0':((0,1,2),(1,1,1),1,(0,0,0))}
def ap(T,p):
    perm,sg,s,t=T;return tuple(s*sg[k]*p[perm[k]]+t[k] for k in range(3))
pairs=collections.defaultdict(list)
for t in ties: pairs[t['a'],t['b']].append(t)
while len(known)<len(c['frames']):
    prog=False
    for (a,b),L in pairs.items():
        if (a in known)==(b in known): continue
        kn,un,kk,uk=(a,b,'a_local','b_local') if a in known else (b,a,'b_local','a_local')
        sols=[]
        for perm in itertools.permutations(range(3)):
          for sg in itertools.product((1,-1),repeat=3):
            for s in scales:
              V=collections.Counter(tuple(g-s*sg[k]*x[uk][perm[k]] for k,g in enumerate(ap(known[kn],x[kk]))) for x in L)
              sols+=[(perm,sg,s,t) for t,n in V.items() if n==int(c['genuine_per_pair'])]
        assert len(sols)==1,(a,b,sols)
        known[un]=sols[0];prog=True
    assert prog
badt=sorted(t['id'] for t in ties if ap(known[t['a']],t['a_local'])!=ap(known[t['b']],t['b_local']))
assert len(badt)==len(pairs)*3,len(badt)
r=D['beacon-ranges.json'];St=[(s['id'],ap(known[s['frame']],s['local']),s['squared_range']) for s in r['stations']]
lo,hi=[int(v) for v in r['bounds']]
res=set()
for it in range(3000):
    S=random.sample(St,4);p0,d0=S[0][1],S[0][2]
    A=[[F(2*(q[k]-p0[k])) for k in range(3)]+[F(d0-d+sum(q[k]**2-p0[k]**2 for k in range(3)))] for _,q,d in S[1:]]
    ok=True
    for col in range(3):
        piv=next((i for i in range(col,3) if A[i][col]),None)
        if piv is None: ok=False;break
        A[col],A[piv]=A[piv],A[col];A[col]=[v/A[col][col] for v in A[col]]
        for i in range(3):
            if i!=col: A[i]=[a-A[i][col]*b for a,b in zip(A[i],A[col])]
    if not ok: continue
    X=[A[i][3] for i in range(3)]
    if any(v.denominator>1 or not lo<=v<=hi for v in X): continue
    bad=[n for n,q,d in St if sum((X[k]-q[k])**2 for k in range(3))!=d]
    if len(St)-len(bad)==int(r['genuine_ranges']): res.add(('%d,%d,%d'%tuple(X),','.join(sorted(bad))))
assert len(res)==1,res
x,bad=res.pop()
rest=[t for t in St if t[0] in bad.split(',')]
fx=set()
for it in range(3000):
    S=random.sample(rest,4);p0,d0=S[0][1],S[0][2]
    A=[[F(2*(q[k]-p0[k])) for k in range(3)]+[F(d0-d+sum(q[k]**2-p0[k]**2 for k in range(3)))] for _,q,d in S[1:]]
    ok=True
    for col in range(3):
        piv=next((i for i in range(col,3) if A[i][col]),None)
        if piv is None: ok=False;break
        A[col],A[piv]=A[piv],A[col];A[col]=[v/A[col][col] for v in A[col]]
        for i in range(3):
            if i!=col: A[i]=[a-A[i][col]*b for a,b in zip(A[i],A[col])]
    if not ok: continue
    X=[A[i][3] for i in range(3)]
    w=[n for n,q,d in rest if sum((X[k]-q[k])**2 for k in range(3))!=d]
    if len(rest)-len(w)==15: fx.add(','.join(sorted(w)))
assert len(fx)==1,fx
pass
# damaged ranges: the three altered readings only
a1=x+'|'+','.join(badt)+'|'+bad
m=P[1][2]['phase-mesh.json'];p=int(m['modulus']);an,av=m['anchor'];av=int(av);N=m['nodes'];E=m['readings']
dl={}
for e in E: dl[e['a'],e['b']]=e['delta'];dl[e['b'],e['a']]=-e['delta']%p
ph={u:(av if u==an else (av+collections.Counter((dl[an,v]+dl[v,u])%p for v in N if v not in(an,u)).most_common(1)[0][0])%p) for u in N}
for it in range(10):
    for u in N:
        if u!=an: ph[u]=collections.Counter((ph[v]+dl[v,u])%p for v in N if v!=u).most_common(1)[0][0]
bp=sorted(e['id'] for e in E if (ph[e['b']]-ph[e['a']])%p!=e['delta']%p)
print(len(bad.split(',')),len(bp),m['faults'])
assert len(bp)==int(m['faults'])
a2=','.join(str(ph[u]) for u in N)+'|'+','.join(bp)
open('a26.txt','w').write(a1+'\n'+a2)
open('a26x.txt','w').write(x+'\n'+bad)
