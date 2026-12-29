import sys;sys.path.insert(0,'.')
from lib import *
import random
import numpy as np
P=load(52)
d=P[0][2]['observations.json'];p=int(d['p']);pr=d['probes'];N=6
# decrypt map: x = B*y + c, fitted from probes either direction
def fit(rows):
    R=[]
    for k in range(N):
        for it in range(20000):
            I=random.sample(range(len(rows)),N+1)
            s=solve_mod([rows[i][0]+[1] for i in I],[rows[i][1][k] for i in I],p)
            if s and sum((sum(a*b for a,b in zip(x+[1],s))-y[k])%p!=0 for x,y in rows)<=5: R.append(s);break
        else: raise Exception('nofit')
    return R
a1=None
for inv in(True,False):
    R=fit([(b,a) if inv else (a,b) for a,b in pr])
    out=[]
    for t in d['target']:
        if inv: out+=[sum(a*b for a,b in zip(t+[1],R[k]))%p for k in range(N)]
        else: out+=solve_mod([r[:N] for r in R],[(t[k]-R[k][N])%p for k in range(N)],p)
    if max(out)<256:
        s=bytes(out).rstrip(b'\0')
        if hashlib.sha256(s).hexdigest()==d['answer_sha256']: a1=s.decode();break
assert a1
D=P[1][2];ids=[s[0] for s in D['catalog.json']['stars']];C=np.array([complex(s[1],s[2]) for s in D['catalog.json']['stars']])
p=D['plate.json'];Z=np.array([complex(*q) for q in p['detected_stars']]);F=[complex(*q) for q in p['fiducials']]
idx={n:i for i,n in enumerate(ids)};cand=[idx[c] for c in p['possible_fiducial_ids']]
tol=float(p['matching_tolerance']);lo,hi=map(float,p['scale_bounds'])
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
assert len(match)==int(p['genuine_stars'])
a2=','.join(sorted(ids[i] for i,k in match))+'|'+','.join(sorted(ids[i] for i in fid))
open('a52.txt','w').write(a1+'\n'+a2);print(a1)
