from chain import *; from util import *
import zlib
from ortools.sat.python import cp_model
A,B=load(37)['cryptograms']
o=obs(A)['chronology.json'];m=cp_model.CpModel();P={e:m.NewIntVar(0,23,e) for e in o['events']};m.AddAllDifferent(P.values())
for a,b in o['precedence']: m.Add(P[a]<P[b])
for g in o['groups']:
    s=sorted(g['members']);m.Add(sum(P[x] for x in s)==g['slot_sum']);m.Add(sum((i+1)*P[x] for i,x in enumerate(s))==g['weighted'])
class CB(cp_model.CpSolverSolutionCallback):
    ans=None
    def on_solution_callback(self):
        a=','.join(sorted(P,key=lambda e:self.Value(P[e])))
        if zlib.crc32(a.encode())==o['order_crc32']: self.ans=a;self.StopSearch()
s=cp_model.CpSolver();s.parameters.enumerate_all_solutions=True;s.parameters.max_time_in_seconds=400;cb=CB();s.Solve(m,cb)
a1=cb.ans;print(a1)
o=obs(B)['observations.json'];bs=o['bases']
def digs(n):
    d=[]
    for b in bs: d.append(n%b);n//=b
    return d
perm=[]
for j in range(11):
    c=[i for i in range(11) if all(digs(v)[i]==e[j] for v,e in o['probes'])];assert len(c)==1;perm.append(c[0])
d=[0]*11
for j,i in enumerate(perm): d[i]=o['target'][j]
n=0;mu=1
for x,b in zip(d,bs): n+=x*mu;mu*=b
a2=str(n);print(a2,sha(a2)==o['answer_sha256'])
submit(37,[a1,a2])
