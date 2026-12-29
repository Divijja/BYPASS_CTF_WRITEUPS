import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
P=load(22)
d=P[0][2]['observations.json'];C=[]
for p,s,pr,a,b,q,c in d['rows']:
    C.append((p,[v for v in range(p) if (v*v-s*v+pr)%p==0 and ((a*v*v+b*v)%p==q or (v**3+3*v+5)%p==c)]))
a1=None
for choice in itertools.product(*[c for p,c in C]):
    x,M=0,1
    for (p,_),v in zip(C,choice): x+=M*((v-x)*pow(M,-1,p)%p);M*=p
    if hashlib.sha256(str(x).encode()).hexdigest()==d['answer_sha256']: a1=str(x);break
assert a1
d=P[1][2]['foundry.json'];w,h=int(d['width']),int(d['height']);holes={tuple(x) for x in d['holes']}
cells={(x,y) for x in range(w) for y in range(h)}-holes
M=cp_model.CpModel();V={}
for pid,sh in d['pieces'].items():
    ors=set()
    for sw in(0,1):
      for sx in(1,-1):
        for sy in(1,-1):
          t=[(sx*(b if sw else a),sy*(a if sw else b)) for a,b in sh]
          mx=min(t);ors.add(tuple(sorted((a-mx[0],b-mx[1]) for a,b in t)))
    pl=set()
    for o in ors:
        for x in range(w):
          for y in range(h):
            c=frozenset((x+a,y+b) for a,b in o)
            if c<=cells and tuple(d['anchors'][pid]) in c: pl.add(c)
    V[pid]=[(M.NewBoolVar(''),c) for c in pl];M.AddExactlyOne(v for v,c in V[pid])
for c in cells: M.AddExactlyOne(v for l in V.values() for v,s in l if c in s)
S=cp_model.CpSolver();assert S.Solve(M) in(2,4)
a2='|'.join(pid+':'+','.join('%d.%d'%c for c in sorted(next(s for v,s in V[pid] if S.Value(v)),key=lambda c:(c[1],c[0]))) for pid in sorted(V))
print(a1,a2[:60]);open('a22.txt','w').write(a1+'\n'+a2)
