import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
P=load(54)
d=P[0][2]['inventory.json']; M=cp_model.CpModel(); I=d['items']
X=[M.NewBoolVar('') for _ in I]
M.Add(sum(x*i['mass'] for x,i in zip(X,I))==int(d['total_mass']))
M.Add(sum(x*i['flux'] for x,i in zip(X,I))==int(d['total_flux']))
cl=sorted({i['class'] for i in I})
for c,n in zip(cl,d['class_counts']): M.Add(sum(x for x,i in zip(X,I) if i['class']==c)==n)
S=cp_model.CpSolver(); S.parameters.num_workers=8; assert S.Solve(M) in(2,4)
a1=','.join(sorted(i['id'] for x,i in zip(X,I) if S.Value(x))); print(a1)
d=P[1][2]['clock-register.json'];G=d['gain_options'];bl,bh=[int(v) for v in d['bias_bounds']];pl,ph=[int(v) for v in d['step_period_bounds']]
cal=collections.defaultdict(list)
for x in d['calibration']: cal[x['device']].append((x['reference'],x['raw']))
F={}
for k,v in cal.items():
    s=[]
    for g in G:
        for p in range(pl,ph+1):
            b,m=collections.Counter(y-g*x-x//p for x,y in v).most_common(1)[0]
            if m==len(v)-int(d['bad_per_device']) and bl<=b<=bh: s.append((g,b,p))
    assert len(s)==1,(k,s);F[k]=s[0]
ev=[]
for e in d['events']:
    g,b,p=F[e['device']];v=e['raw']-b;t0=v*p//(g*p+1)
    ts=[t for t in range(t0-3,t0+4) if g*t+t//p==v];assert len(ts)==1;ev.append((ts[0],e['id']))
a2=','.join(i for t,i in sorted(ev))+'|'+';'.join('%s:%d,%d,%d'%(k,*F[k]) for k in sorted(F))
open('a54.txt','w').write(a1+'\n'+a2)
