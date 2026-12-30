import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(19);g={o['name']:o['json'] for o in A['observations']};c=g['calibration.json'];q=c['quantum']
pc=Counter(tuple(p['canonical'].index(v) for v in p['sensor_b']) for p in c['feature_pairs'] if len(set(p['canonical']))==8 and sorted(p['canonical'])==sorted(p['sensor_b']));print(pc.most_common(2));perm=pc.most_common(1)[0][0]
G=[]
for gn in c['gain_options']:
    for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1):
        k=sum((gn*x['level']+b)//q*q!=x['reading'] for x in c['gain_calibration'])
        if k<=c['gain_faults']:G.append((k,gn,b))
print(G);_,gn,bi=min(G)
Ar=g['instrument-a.json'];Br=g['instrument-b.json'];X=np.array([[1]+r['features'] for r in Ar['rows']],float);Y=np.array([r['reading'] for r in Ar['rows']],float)
rs=np.random.default_rng(0);models=set()
for _ in range(4000):
    s=rs.choice(len(X),9,replace=False)
    try:w=np.linalg.solve(X[s],Y[s])
    except np.linalg.LinAlgError:continue
    if abs(w-w.round()).max()<1e-6 and abs(w).max()<=27:
        w=w.round();models.add(tuple(int(v) for v in w))
print(len(models))
res=[]
for w in models:
    ba=[r['id'] for r in Ar['rows'] if np.dot(w,[1]+r['features'])!=r['reading']]
    bb=[]
    for r in Br['rows']:
        xc=[0]*8
        for j,k in enumerate(perm):xc[k]=r['features'][j]
        mv=int(np.dot(w,[1]+xc))
        if (gn*mv+bi)//q*q!=r['reading']:bb.append(r['id'])
    res.append((len(ba),len(bb),w,ba,bb))
for r in sorted(res)[:6]:print(r[:3])
sel=[r for r in res if r[0]==Ar['bad_count'] and r[1]==Br['bad_count']];print(len(sel))
_,_,w,ba,bb=sel[0];a1=','.join(map(str,w))+'|'+','.join(map(str,perm))+f'|{gn},{bi}|'+','.join(sorted(ba+bb))
a2=trellis(B);print(a1,a2);fin(19,a1,a2)
