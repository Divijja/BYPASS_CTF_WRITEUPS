from lib import *
import numpy as np
from scipy.optimize import milp,LinearConstraint,Bounds
E=load(5,open('a4').read())['network.json'];L=E['label_calibration'];T=E['probe_tests'];N=25;K=E['max_corrupt_per_channel']
score=[collections.Counter() for _ in range(N)]
for a,b in L:
    for s,v in enumerate(b):
        for j,w in enumerate(a):
            if v==w: score[s][j]+=1
print(len(L),len(T),[c.most_common(2) for c in score][:6])
from scipy.optimize import linear_sum_assignment
S=np.array([[score[s][j] for j in range(N)] for s in range(N)])
perm=list(linear_sum_assignment(S,maximize=True)[1]);print(perm,[S[s,perm[s]] for s in range(N)])
P=np.array([t['probe'] for t in T]);O=np.array([t['measured'] for t in T]);m=len(T)
adj=np.zeros((N,N),int)
for s,v in enumerate(perm):
    y=O[:,s];nv=N+m;A=[];lo=[];hi=[]
    for k in range(m):
        for sg,l,h in ((500,-np.inf,y[k]),(-500,y[k],np.inf)):
            r=np.zeros(nv);r[:N]=P[k];r[N+k]=-sg;A.append(r);lo.append(l);hi.append(h)
    r=np.zeros(nv);r[N:]=1;A.append(r);lo.append(0);hi.append(K)
    c=np.zeros(nv);c[N:]=1
    ub=np.ones(nv);ub[v]=0
    res=milp(c,constraints=LinearConstraint(np.array(A),lo,hi),integrality=np.ones(nv),bounds=Bounds(0,ub),options={'time_limit':20})
    adj[v]=np.round(res.x[:N]);print(v,int(res.fun),end='; ')
print('\nasym',int((adj!=adj.T).sum()))
if (adj==adj.T).all():
    a5=','.join(f'V{i:02}>V{j:02}' for i in range(N) for j in range(i+1,N) if adj[i,j])+'|'+','.join(map(str,perm))
    print(a5);open('a5','w').write(a5);show(6,a5)
