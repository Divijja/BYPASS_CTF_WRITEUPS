from lib import *
import numpy as np
E=load(17,open('a16').read());C=E['calibration.json'];A=E['instrument-a.json'];B=E['instrument-b.json']
FP=C['feature_pairs'];perm=[max(range(8),key=lambda i:sum(p['sensor_b'][j]==p['canonical'][i] for p in FP)) for j in range(8)]
assert sorted(perm)==list(range(8));q=C['quantum']
GB=[(g,b) for g in C['gain_options'] for b in range(C['bias_bounds'][0],C['bias_bounds'][1]+1) if sum((g*r['level']+b)//q*q!=r['reading'] for r in C['gain_calibration'])==C['gain_faults']]
XA=np.array([[1]+r['features'] for r in A['rows']]);ya=np.array([r['reading'] for r in A['rows']])
XB=np.zeros((len(B['rows']),9),int);yb=np.array([r['reading'] for r in B['rows']])
for n,r in enumerate(B['rows']):
    XB[n,0]=1
    for j,i in enumerate(perm): XB[n,1+i]=r['features'][j]
na,nbx=len(ya),len(yb);print(perm,GB,na,nbx,A['bad_count'],B['bad_count'])
rng=np.random.default_rng(1);seen=set();models=[]
for it in range(400000):
    idx=rng.choice(na,9,replace=False)
    try: w=np.linalg.solve(XA[idx],ya[idx])
    except: continue
    r=np.round(w).astype(int)
    if np.abs(w-r).max()>1e-6 or np.abs(r).max()>27 or tuple(r) in seen: continue
    seen.add(tuple(r));cnt=int((XA@r==ya).sum())
    if cnt>=20:
        models.append((r,cnt));print('model',r,cnt,it)
        if cnt==na-A['bad_count']:
            for g,b in GB:
                ok=(g*(XB@r)+b)//q*q==yb
                if ok.sum()==nbx-B['bad_count']:
                    bad=sorted([x['id'] for x,o in zip(A['rows'],XA@r==ya) if not o]+[x['id'] for x,o in zip(B['rows'],ok) if not o])
                    a=','.join(map(str,r))+'|'+','.join(map(str,perm))+f'|{g},{b}|'+','.join(bad)
                    try: note(18,a)
                    except Exception: print('nope',g,b);continue
                    open('a17','w').write(a);show(18,a);raise SystemExit
