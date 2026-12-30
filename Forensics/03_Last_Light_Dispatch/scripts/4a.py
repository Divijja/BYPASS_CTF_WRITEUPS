import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,random
A,B=load(4);e=A['observations'][0]['json'];W,H=e['width'],e['height'];M=e['measurements']
T=[];y=[]
for r in range(H):v=np.zeros(36);v[r*W:(r+1)*W]=1;T.append(v);y.append(e['row_totals'][r])
for c in range(W):v=np.zeros(36);v[c::W]=1;T.append(v);y.append(e['column_totals'][c])
T=np.array(T);y=np.array(y,float);Mm=np.array([m['mask'] for m in M],float);My=np.array([m['reading'] for m in M],float)
random.seed(1);sol=set()
for _ in range(20000):
    s=random.sample(range(len(M)),26);X=np.r_[T,Mm[s]];Y=np.r_[y,My[s]]
    x,res,rk,_=np.linalg.lstsq(X,Y,rcond=None)
    if rk<36:continue
    xr=x.round()
    if abs(x-xr).max()<1e-6 and xr.min()>=0 and xr.max()<=3 and (T@xr==y).all():
        bad=[M[i]['id'] for i in np.nonzero(Mm@xr!=My)[0]]
        if len(bad)<=e['faults']:sol.add((''.join(str(int(v)) for v in xr),tuple(sorted(bad))))
        if len(sol):break
print(sol)
