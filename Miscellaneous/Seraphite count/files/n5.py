import json,itertools,random
import numpy as np
exec(open('chain.py').read())
ev={e['name']:e['json'] for e in json.load(open('note5.json'))['evidence']}
rc=ev['relative-control.json']; br=ev['beacon-ranges.json']
print({k:v for k,v in br.items() if k!='stations'}, {k:v for k,v in rc.items() if k!='ties'})
Ms=[]
for p in itertools.permutations(range(3)):
    for s in itertools.product((1,-1),repeat=3):
        m=np.zeros((3,3),int)
        for i in range(3): m[i,p[i]]=s[i]
        Ms.append(m)
from fractions import Fraction
rel={}
pairs={}
for t in rc['ties']: pairs.setdefault((t['a'],t['b']),[]).append(t)
bad=[]
for (a,b),ts in pairs.items():
    A=np.array([t['a_local'] for t in ts]);B=np.array([t['b_local'] for t in ts])
    best=(0,)
    for M in Ms:
      for r in {Fraction(x,y) for x in (1,2,3) for y in (1,2,3)}:
        # r.den*a - r.num*M b = const
        R=A*r.denominator-(B@M.T)*r.numerator
        u,c=np.unique(R,axis=0,return_counts=True)
        if c.max()>best[0]: best=(c.max(),M,r,u[c.argmax()],[t['id'] for t,row in zip(ts,R) if (row!=u[c.argmax()]).any()])
    n,M,r,k,bd=best
    print(a,b,n,r,bd)
    bad+=bd
    rel[a,b]=(M,r,np.array([Fraction(int(v),r.denominator) for v in k],object))
T={'F0':(np.eye(3,dtype=int).astype(object),Fraction(1),np.array([0,0,0],object))}
while len(T)<5:
    for (a,b),(M,r,k) in rel.items():
        # x_a = r M x_b + k
        if a in T and b not in T:
            R,s,o=T[a]; T[b]=(R@M.astype(object),s*r,o+s*(R@k))
        elif b in T and a not in T:
            R,s,o=T[b]; R2=R@M.T.astype(object); s2=s/r; T[a]=(R2,s2,o-s2*(R2@k))
for f,(R,s,o) in T.items(): print(f,s,o)
G=[];
for st in br['stations']:
    R,s,o=T[st['frame']]; G.append((st['id'],[s*v+o_ for v,o_ in zip(R@np.array(st['local'],object),o)],st['squared_range']))
P=np.array([[float(v) for v in g[1]] for g in G]);Q=np.array([g[2] for g in G],float)
found={}
random.seed(1)
for _ in range(60000):
    i=random.sample(range(len(G)),4)
    A=2*(P[i[1:]]-P[i[0]]); rhs=(P[i[1:]]**2).sum(1)-(P[i[0]]**2).sum()-Q[i[1:]]+Q[i[0]]
    if abs(np.linalg.det(A))<1: continue
    x=np.rint(np.linalg.solve(A,rhs)).astype(int)
    if tuple(x) in found: continue
    ok=[g[0] for g in G if sum((v-int(w))**2 for v,w in zip(g[1],x))==g[2]]
    if len(ok)>=4: found[tuple(x)]=ok
for x,ok in found.items():
    if len(ok)>6: print(x,len(ok))
true=[x for x,ok in found.items() if len(ok)==17]; print(true)
x=true[0]
# every station not supporting the true beacon counts: the altered ones and the decoys
br_bad=sorted(g[0] for g in G if g[0] not in found[x])
ans='%d,%d,%d|'%tuple(x)+','.join(sorted(bad))+'|'+','.join(br_bad)
print(ans)
json.dump(ans,open('a5.json','w'))
unlock(6,ans)
