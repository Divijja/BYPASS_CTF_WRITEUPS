from chain import *; from util import *
import zlib
from ortools.sat.python import cp_model
A,B=load(29)['cryptograms']
o=obs(A)['observations.json'];C=o['constraints'];names=sorted({x for c in C for x in c[:2]})
m=cp_model.CpModel();P={n:m.NewIntVar(-100000,100000,n) for n in names};ok=[]
for a,b,d in C:
    v=m.NewBoolVar('');m.Add(P[b]-P[a]==d).OnlyEnforceIf(v);ok.append(v)
m.Add(P[names[0]]==0);m.Add(sum(ok)>=len(C)-6)
s=cp_model.CpSolver();s.parameters.num_workers=8;assert s.Solve(m) in(2,4)
for sign in (1,-1):
    a1=','.join(sorted(names,key=lambda n:sign*s.Value(P[n])))
    if sha(a1)==o['answer_sha256']: break
print(a1[:60],sha(a1)==o['answer_sha256'])
o=obs(B)['parity-card.json'];K={int(k):v for k,v in o['known'].items()}
rows=[];v=[]
for q in o['parities']: rows.append([int(i in q['cells']) for i in range(169)]);v.append(q['parity'])
for i,b in K.items(): rows.append([int(j==i) for j in range(169)]);v.append(b)
x=solve(rows,v,2);a2=''.join(map(str,x));print(len(kernel(rows,2)),zlib.crc32(a2.encode())==o['checksum'])
submit(29,[a1,a2])
