import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
import random
P=load(40)
d=P[0][2]['observations.json'];p=257
def ap(m,x):
    a,b,c,e=m
    n,dn=(a,c) if x==257 else ((a*x+b)%p,(c*x+e)%p)
    return n*pow(dn,-1,p)%p if dn else 257
def rows(x,y):
    X,Z=(1,0) if x==257 else (x,1);Y,W=(1,0) if y==257 else (y,1)
    return [X*W%p,Z*W%p,-X*Y%p,-Z*Y%p]
pr=d['probes']
while True:
    S=random.sample(pr,3);A=[rows(x,y) for x,y in S];m=None
    for k in range(4):
        s=solve_mod(A+[[int(i==k) for i in range(4)]],[0,0,0,1],p)
        if s: m=s;break
    if m and (m[0]*m[3]-m[1]*m[2])%p and sum(ap(m,x)!=y for x,y in pr)==9: break
inv=(m[3],-m[1]%p,-m[2]%p,m[0])
a1=bytes(ap(inv,y) for y in d['target']).rstrip(b'\0');assert hashlib.sha256(a1).hexdigest()==d['answer_sha256']
d=P[1][2]['schedule.json'];J=d['jobs'];C=d['crews'];tc=int(d['travel_charge']);F=d['fees'];IT=d['initial_travel'];TT=d['transfer_time'];TF=d['transfer_fee']
opts=[]
for c in range(len(C)):
    o=[]
    for i,j in itertools.permutations(range(len(J)),2):
        if F[c][i] is None or F[c][j] is None or TT[i][j] is None or TF[i][j] is None or IT[c][i] is None: continue
        s=max(J[i]['earliest'],C[c]['ready']+IT[c][i]);f=s+J[i]['duration']
        s2=max(J[j]['earliest'],f+TT[i][j]);f2=s2+J[j]['duration']
        if f>J[i]['latest_finish'] or f2>J[j]['latest_finish']: continue
        use=[]
        if J[i]['equipment']: use+=range(s,f)
        if J[j]['equipment']: use+=range(s2,f2)
        o.append((J[i]['id'],J[j]['id'],F[c][i]+F[c][j]+TF[i][j]+IT[c][i]*tc,use))
    opts.append(sorted(o))
def solve(fix,target=None):
    M=cp_model.CpModel();X=[[M.NewBoolVar('') for _ in o] for o in opts]
    job=collections.defaultdict(list);tm=collections.defaultdict(list);obj=[]
    for c,o in enumerate(opts):
        M.AddExactlyOne(X[c])
        for v,(i,j,cost,use) in zip(X[c],o):
            job[i].append(v);job[j].append(v);obj.append(cost*v)
            for t in use: tm[t].append(v)
    for l in job.values(): M.AddExactlyOne(l)
    for l in tm.values(): M.AddAtMostOne(l)
    for c,k in fix.items(): M.Add(X[c][k]==1)
    if target is None: M.Minimize(sum(obj))
    else: M.Add(sum(obj)==target)
    S=cp_model.CpSolver();S.parameters.num_workers=8;r=S.Solve(M)
    if r not in(2,4): return None
    return sum(opts[c][k][2] for c in range(len(opts)) for k in range(len(opts[c])) if S.Value(X[c][k])),[next(k for k in range(len(opts[c])) if S.Value(X[c][k])) for c in range(len(opts))]
best,sol=solve({});fix={}
for c in range(len(opts)):
    for k in range(sol[c]):
        r=solve({**fix,c:k},best)
        if r: sol=r[1];break
    fix[c]=sol[c]
order=sorted(range(len(C)),key=lambda c:C[c]['id'])
a2='|'.join('%s:%s>%s'%(C[c]['id'],opts[c][sol[c]][0],opts[c][sol[c]][1]) for c in order)+'|%d'%best
open('a40.txt','w').write(a1.decode()+'\n'+a2);print(a2)
