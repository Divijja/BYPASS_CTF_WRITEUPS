import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np
from ortools.sat.python import cp_model
P=load(10)
d=P[0][2]['chronology.json'];E=d['events'];M=cp_model.CpModel()
X={e:M.NewIntVar(0,23,e) for e in E};M.AddAllDifferent(list(X.values()))
for a,b in d['precedence']: M.Add(X[a]<X[b])
for g in d['groups']:
    M.Add(sum(X[m] for m in g['members'])==g['slot_sum'])
    M.Add(sum((i+1)*X[m] for i,m in enumerate(sorted(g['members'])))==g['weighted'])
class CB(cp_model.CpSolverSolutionCallback):
    res=None;n=0
    def on_solution_callback(s):
        o=','.join(sorted(E,key=lambda e:s.Value(X[e])));s.n+=1
        if zlib.crc32(o.encode())==d['order_crc32']: s.res=o;s.StopSearch()
S=cp_model.CpSolver();S.parameters.enumerate_all_solutions=True;cb=CB();S.Solve(M,cb);a1=cb.res;assert a1;print(cb.n,a1[:50])
D=P[1][2];ids=[s[0] for s in D['catalog.json']['stars']];C=np.array([complex(s[1],s[2]) for s in D['catalog.json']['stars']])
p=D['plate.json'];Z=np.array([complex(*q) for q in p['detected_stars']]);F=[complex(*q) for q in p['fiducials']]
idx={n:i for i,n in enumerate(ids)};cand=[idx[c] for c in p['possible_fiducial_ids']]
tol=p['matching_tolerance'];lo,hi=p['scale_bounds']
best=[]
def run():
  for refl in (False,True):
    Q=np.conj(C) if refl else C
    for a in cand:
        for b in cand:
            if a==b: continue
            A=(F[1]-F[0])/(Q[b]-Q[a])
            if not lo*0.99<=abs(A)<=hi*1.01: continue
            B=F[0]-A*Q[a]
            W=A*Q[cand]+B
            m=[int(np.argmin(abs(W-f))) for f in F]
            if len(set(m))<5 or max(abs(W[m[k]]-F[k]) for k in range(5))>15: continue
            fid=[cand[k] for k in m]
            pa=list(zip([Q[i] for i in fid],F))
            for it in range(4):
                Mx=np.array([[u,1] for u,v in pa]);A,B=np.linalg.lstsq(Mx,np.array([v for u,v in pa]),rcond=None)[0]
                W=A*Q+B
                dist=abs(W[:,None]-Z[None,:]);j=dist.argmin(1)
                match=[(i,int(j[i])) for i in range(len(C)) if dist[i,j[i]]<=tol and i not in fid]
                pa=[(Q[i],Z[k]) for i,k in match]+[(Q[i],f) for i,f in zip(fid,F)]
            best.append((len(match),abs(A),refl,max(abs(W[fid]-np.array(F))),len(best)));
            if len(match)>=30: return match,fid,abs(A),refl
r=run();print(sorted(best,reverse=True)[:5],len(best));match,fid,sc,refl=r;print(len(match),sc,refl,len({k for i,k in match}))
assert len(match)==42
a2=','.join(sorted(ids[i] for i,k in match))+'|'+','.join(sorted(ids[i] for i in fid))
open('a10.txt','w').write(a1+'\n'+a2)
