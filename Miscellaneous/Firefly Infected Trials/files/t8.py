from t0 import *
import itertools,random,numpy as np
obs={o['name']:o['json'] for o in cases(8)[0]['observations']}['network.json']
cal=obs['label_calibration'];n=25;perm=[]
for k in range(n):
    s=sorted((sum(e[k]==c[i] for c,e in cal),i) for i in range(n));assert s[-1][0]>=13;perm.append(s[-1][1])
assert len(set(perm))==n
A=np.array([t['probe'] for t in obs['probe_tests']],float);Y=np.array([t['measured'] for t in obs['probe_tests']],float)
adj=[None]*n;random.seed(0)
for k in range(n):
    v=perm[k];cols=[i for i in range(n) if i!=v]
    for it in range(5000):
        idx=random.sample(range(75),30)
        w=np.linalg.lstsq(A[idx][:,cols],Y[idx,k],rcond=None)[0];wr=np.rint(w)
        if np.abs(w-wr).max()<1e-6 and set(wr)<= {0,1} and (np.abs(A[:,cols]@wr-Y[:,k])>0.5).sum()<=6:
            adj[v]={c for c,b in zip(cols,wr) if b};break
    else:raise SystemExit('fail')
assert all((b in adj[a])==(a in adj[b]) for a in range(n) for b in range(n))
a1=','.join(sorted(f'V{a:02}>V{b:02}' for a in range(n) for b in adj[a] if a<b))+'|'+','.join(map(str,perm))
open('ans8a','w').write(a1)
s=data(8,1);N=s['names'];C=s['constraints']
def ok(pos,c):
    if c['a'] not in pos or c['b'] not in pos:return True
    a,b=pos[c['a']],pos[c['b']];d=abs(a-b);k=c['kind'];v=c['value']
    if k=='distance':return d==v
    if k=='parity':return d%2==v
    if k=='gap':return d>=v
    return a<b
sols=[]
def go(order,pos):
    if len(order)==10:sols.append(order);return
    for x in N:
        if x not in pos:
            pos[x]=len(order)
            if all(ok(pos,c) for c in C):go(order+[x],pos)
            del pos[x]
go([],{})
print(len(sols), {(c['kind'],c['value']) for c in C if c['kind']=='before'})
answer(8,[a1,','.join(sols[0])])
