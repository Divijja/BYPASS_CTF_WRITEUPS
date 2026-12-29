from chain import *; from util import *
from ortools.sat.python import cp_model
A,B=load(17)['cryptograms']
o=obs(A)['spectrum-graph.json'];n=len(o['costs'])
m=cp_model.CpModel();X=[[m.NewBoolVar(f'{i}{c}') for c in range(4)] for i in range(n)]
for i in range(n): m.AddExactlyOne(X[i])
for a,b in o['edges']:
    for c in range(4): m.AddBoolOr([X[a][c].Not(),X[b][c].Not()])
cost=sum(o['costs'][i][c]*X[i][c] for i in range(n) for c in range(4))
def run():
    s=cp_model.CpSolver();s.parameters.num_workers=8;st=s.Solve(m);return s,st
m.Minimize(cost);s,st=run();assert st==4;best=int(s.ObjectiveValue());m.Add(cost==best);res=''
for i in range(n):
    e=sum(c*X[i][c] for c in range(4));m.Minimize(e);s,st=run();assert st==4;v=int(s.ObjectiveValue());m.Add(e==v);res+=str(v)
a1=f'{best}|{res}';print(a1)
o=obs(B)['binary-calibration.json'];w=o['width'];T=o['traces']
rows=[[(x>>i)&1 for i in range(w)]+[1] for x,y in T];M=[]
for j in range(w):
    v=[(y>>j)&1 for x,y in T]
    while True:
        S=random.sample(range(len(T)),24);c=solve([rows[k] for k in S],[v[k] for k in S],2)
        if c and sum((sum(a*b for a,b in zip(r,c))&1)!=t for r,t in zip(rows,v))<=o['max_faults_per_output_bit']: break
    M.append(c)
inp=[]
for y in o['capture']:
    x=solve([c[:w] for c in M],[((y>>j)&1)^M[j][w] for j in range(w)],2)
    inp.append(sum(b<<i for i,b in enumerate(x)))
a2=','.join(f'{x:05x}' for x in inp);print(a2[:80])
submit(17,[a1,a2])
