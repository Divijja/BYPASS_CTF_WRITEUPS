from t0 import *
import itertools,random,numpy as np
x=data(13);L=x['left_preferences'];R=x['right_preferences'];C=x['costs'];n=9
lr=[{v:i for i,v in enumerate(p)} for p in L];rr=[{v:i for i,v in enumerate(p)} for p in R]
best=None
for p in itertools.permutations(range(n)):
    c=sum(C[i][p[i]] for i in range(n))
    if best and c>=best[0]:continue
    inv=[0]*n
    for i,j in enumerate(p):inv[j]=i
    if any(lr[i][j]<lr[i][p[i]] and rr[j][i]<rr[j][inv[j]] for i in range(n) for j in range(n)):continue
    best=(c,p)
a1=f"{best[0]}|{','.join(map(str,best[1]))}"
y=data(13,1);M=y['measurements'];A=np.array([m['mask'] for m in M],float);b=np.array([m['reading'] for m in M],float)
T=[];tv=[]
for r in range(6):
    v=np.zeros(36);v[6*r:6*r+6]=1;T.append(v);tv.append(y['row_totals'][r])
for c in range(6):
    v=np.zeros(36);v[c::6]=1;T.append(v);tv.append(y['column_totals'][c])
T=np.array(T);tv=np.array(tv,float);random.seed(0)
for it in range(1000000):
    idx=random.sample(range(60),28)
    S=np.vstack([T,A[idx]]);s=np.concatenate([tv,b[idx]])
    w,_,rank,_=np.linalg.lstsq(S,s,rcond=None)
    if rank<36:continue
    wr=np.rint(w)
    if np.abs(w-wr).max()>1e-6 or wr.min()<0 or wr.max()>3:continue
    bad=np.nonzero(np.abs(A@wr-b)>0.5)[0]
    if len(bad)<=7:print(it,len(bad));break
a2=''.join(str(int(v)) for v in wr)+'|'+','.join(sorted(M[i]['id'] for i in bad))
answer(13,[a1,a2])
