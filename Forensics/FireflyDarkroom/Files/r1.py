import sys; sys.path.append(sys.argv[2])
from common import *
from ortools.sat.python import cp_model as cp
o=sys.argv[1]
J=load(o,1)[0]['json']; m=cp.CpModel(); v={x:m.NewIntVar(0,9,x) for x in J['names']}; m.AddAllDifferent(v.values())
for c in J['constraints']:
    a,b,k,val=v[c['a']],v[c['b']],c['kind'],c['value']
    if k=='before': m.Add(a<b); continue
    d=m.NewIntVar(0,9,''); m.AddAbsEquality(d,a-b)
    if k=='distance': m.Add(d==val)
    elif k=='parity': m.AddModuloEquality(val,d,2)
    elif k=='gap': m.Add(d>=val)
    else: raise Exception(k)
s=cp.CpSolver(); assert s.Solve(m) in (cp.OPTIMAL,cp.FEASIBLE)
sol=sorted(v,key=lambda x:s.Value(v[x])); a=','.join(sol)
m.AddBoolOr([])  if False else None
push(o,1,a)
