import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
import numpy as np
A,B=load(29);e=A['observations'][0]['json'];N=e['nodes'];n=len(N)
pc=Counter(tuple(c.index(v) for v in x) for c,x in e['label_calibration'] if sorted(c)==sorted(x));print(pc.most_common(2));perm=pc.most_common(1)[0][0]
P=np.array([t['probe'] for t in e['probe_tests']],float);Mz=np.array([t['measured'] for t in e['probe_tests']],float)
adj=np.zeros((n,n),int);rs=np.random.default_rng(1)
for j in range(n):
    v=perm[j];y=Mz[:,j]
    for _ in range(5000):
        s=rs.choice(len(P),30,replace=False);w,*_=np.linalg.lstsq(P[s],y[s],rcond=None);a=(w>0.5).astype(int);a[v]=0
        if (P@a!=y).sum()<=e['max_corrupt_per_channel']:adj[v]=a;break
    else:print('fail',j)
print((adj==adj.T).all())
a1=','.join(f'{N[i]}>{N[j]}' for i in range(n) for j in range(i+1,n) if adj[i,j])+'|'+','.join(map(str,perm))
a2=nlparity(B['observations'][0]['json']);print(a1);fin(29,a1,a2)
