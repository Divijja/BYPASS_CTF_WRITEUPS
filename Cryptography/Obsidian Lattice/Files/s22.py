from chain import *; from util import *
from fractions import Fraction as Fr
from ortools.sat.python import cp_model
A,B=load(22)['cryptograms']
o=obs(A)['foundry.json'];W,H=o['width'],o['height'];holes={tuple(h) for h in o['holes']}
def orients(c):
    out=set()
    for fx in (1,-1):
        pts=[(fx*x,y) for x,y in c]
        for _ in range(4):
            pts=[(-y,x) for x,y in pts];mx=min(x for x,y in pts);my=min(y for x,y in pts)
            out.add(frozenset((x-mx,y-my) for x,y in pts))
    return out
pl=[]
for i,c in o['pieces'].items():
    for s in orients(c):
        for dx in range(W):
            for dy in range(H):
                cells={(x+dx,y+dy) for x,y in s}
                if all(x<W and y<H and (x,y) not in holes for x,y in cells) and tuple(o['anchors'][i]) in cells: pl.append((i,cells))
m=cp_model.CpModel();V=[m.NewBoolVar(str(k)) for k in range(len(pl))]
for i in o['pieces']: m.AddExactlyOne(v for v,(j,_) in zip(V,pl) if j==i)
for x in range(W):
    for y in range(H):
        if (x,y) not in holes: m.AddExactlyOne(v for v,(_,c) in zip(V,pl) if (x,y) in c)
s=cp_model.CpSolver();s.parameters.num_workers=8;assert s.Solve(m) in (2,4)
sel={i:c for v,(i,c) in zip(V,pl) if s.Value(v)}
a1='|'.join(i+':'+','.join(f'{x}.{y}' for x,y in sorted(sel[i],key=lambda q:(q[1],q[0]))) for i in sorted(sel));print(a1[:100])
o=obs(B)['observations.json'];P=10**9+7
f=lambda s:(Fr(s).numerator*pow(Fr(s).denominator,-1,P))%P
C=[(x,y,f(u),f(v)) for x,y,u,v in o['control']]
def rows(x,y,u,v):
    # u*(g x + h y + 101) = a x + b y + c
    return ([x,y,1,0,0,0,-u*x,-u*y],101*u),([0,0,0,x,y,1,-v*x,-v*y],101*v)
def ok(h,x,y,u,v):
    a,b,c,d,e,g,p,q=h;D=(p*x+q*y+101)%P
    return (a*x+b*y+c-u*D)%P==0 and (d*x+e*y+g-v*D)%P==0
while True:
    R=[r for pt in random.sample(C,4) for r in rows(*pt)]
    h=solve([r for r,_ in R],[t for _,t in R],P)
    if h and sum(not ok(h,*pt) for pt in C)<=5: break
u,v=map(f,o['photograph'])
for x in range(1,12):
    for y in range(1,12):
        if ok(h,x,y,u,v): a2=f'{x},{y}';print(a2,sha(a2)==o['answer_sha256'])
submit(22,[a1,a2])
