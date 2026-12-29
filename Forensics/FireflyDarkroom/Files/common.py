import json,re,sys
def load(o,k):
    t=open(o+f'/rec{k}.html',encoding='utf-8').read()
    return [f for s in re.findall(r'<script type="application/json">(.*?)</script>',t,re.S) for f in json.loads(s)]
def push(o,k,a):
    import os
    p=o+'/answers.json'; l=json.load(open(p)) if os.path.exists(p) else []
    l=l[:k-1]+[a]; json.dump(l,open(p,'w')); print('A%d:'%k,a[:300])
from ortools.sat.python import cp_model as cp
def solve(m):
    s=cp.CpSolver(); s.parameters.max_time_in_seconds=300; s.parameters.num_workers=8
    r=s.Solve(m); assert r in (cp.OPTIMAL,cp.FEASIBLE),s.StatusName(r); return s
def unique(m,s,vs):
    bs=[]
    for v in vs:
        b=m.NewBoolVar(''); m.Add(v!=s.Value(v)).OnlyEnforceIf(b); bs.append(b)
    m.AddBoolOr(bs); t=cp.CpSolver(); t.parameters.max_time_in_seconds=300; t.parameters.num_workers=8
    return t.StatusName(t.Solve(m))
