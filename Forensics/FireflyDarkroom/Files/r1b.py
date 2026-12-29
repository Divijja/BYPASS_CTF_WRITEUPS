import sys; sys.path.append(sys.argv[2])
from common import *
o=sys.argv[1]; R=load(o,1)
J=R[0]['json']; m=cp.CpModel(); v={x:m.NewIntVar(0,9,x) for x in J['names']}; m.AddAllDifferent(v.values())
for c in J['constraints']:
    a,b,k,val=v[c['a']],v[c['b']],c['kind'],c['value']
    if k=='before': m.Add(a<b); continue
    d=m.NewIntVar(0,9,''); m.AddAbsEquality(d,a-b)
    if k=='distance': m.Add(d==val)
    elif k=='parity': m.AddModuloEquality(val,d,2)
    elif k=='gap': m.Add(d>=val)
s=solve(m); a1=','.join(sorted(v,key=lambda x:s.Value(v[x]))); print('uniq',unique(m,s,list(v.values())))
J=R[1]['json']; m=cp.CpModel(); g=[m.NewIntVar(0,3,'') for i in range(36)]
for r in range(6): m.Add(sum(g[6*r:6*r+6])==J['row_totals'][r])
for c in range(6): m.Add(sum(g[c::6])==J['column_totals'][c])
ok={}
for q in J['measurements']:
    b=m.NewBoolVar(q['id']); e=sum(x*y for x,y in zip(q['mask'],g))
    m.Add(e==q['reading']).OnlyEnforceIf(b); m.Add(e!=q['reading']).OnlyEnforceIf(b.Not()); ok[q['id']]=b
m.Add(sum(ok.values())==len(ok)-J['faults'])
s=solve(m); bad=sorted(k for k,b in ok.items() if not s.Value(b))
a2=''.join(str(s.Value(x)) for x in g)+'|'+','.join(bad)
print('uniq',unique(m,s,g))
json.dump([a1,a2],open(o+'/answers.json','w')); print(a1,a2)
