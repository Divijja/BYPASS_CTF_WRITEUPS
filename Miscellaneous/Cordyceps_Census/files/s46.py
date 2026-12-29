import sys;sys.path.insert(0,'.')
from lib import *
from ortools.sat.python import cp_model
P=load(46)
d=P[0][2]['observations.json'];w=int(d['width']);img={}
for y,px,m in d['rows']:
    px=px[::-1] if y%2 else px
    for x,v in enumerate(px): img[y,x]=v^(m^17)
ys=sorted({y for y,px,m in d['rows']});al=d['alphabet'];a1=None
for yo in(ys,):
    flat=[img[y,x] for y in yo for x in range(w)]
    c=''.join(al[flat[i]] for i in d['indices'])
    if hashlib.sha256(c.encode()).hexdigest()==d['answer_sha256']: a1=c
assert a1,c
d=P[1][2]['network.json'];N=d['nodes'];n=len(N)
perm=collections.Counter(tuple(a.index(v) for v in b) for a,b in d['label_calibration']).most_common(1)[0][0]
T=d['probe_tests'];maxb=int(d['max_corrupt_per_channel'])
M=cp_model.CpModel();E={}
for i,j in itertools.combinations(range(n),2): E[i,j]=E[j,i]=M.NewBoolVar('')
for slot,v in enumerate(perm):
    bad=[]
    for t in T:
        b=M.NewBoolVar('');M.Add(sum(t['probe'][u]*E[v,u] for u in range(n) if u!=v)==t['measured'][slot]).OnlyEnforceIf(b.Not());bad.append(b)
    M.Add(sum(bad)<=maxb)
S=cp_model.CpSolver();S.parameters.num_workers=8;S.parameters.max_time_in_seconds=500
r=S.Solve(M);assert r in(2,4)
ed=sorted(tuple(sorted((N[i],N[j]))) for i,j in itertools.combinations(range(n),2) if S.Value(E[i,j]))
a2=','.join('%s>%s'%e for e in ed)+'|'+','.join(map(str,perm))
open('a46.txt','w').write(a1+'\n'+a2);print(a1,len(ed))
