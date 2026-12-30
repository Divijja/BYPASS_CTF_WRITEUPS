from lib import *
import random,numpy as np
G=files(15);O=G[0][1]['projection.json']
E=[];y=[]
for r in range(6):E.append([int(i//6==r) for i in range(36)]);y.append(O['row_totals'][r])
for c in range(6):E.append([int(i%6==c) for i in range(36)]);y.append(O['column_totals'][c])
E=np.array(E,float);y=np.array(y,float);M=np.array([m['mask'] for m in O['measurements']],float);R=np.array([m['reading'] for m in O['measurements']],float)
it=0
while 1:
    it+=1;s=random.sample(range(len(R)),26)
    A=np.vstack([E,M[s]]);b=np.r_[y,R[s]]
    x,_,rk,_=np.linalg.lstsq(A,b,rcond=None)
    if rk<36:continue
    x=np.rint(x)
    if x.min()<0 or x.max()>3 or (E@x!=y).any():continue
    bad=np.nonzero(M@x!=R)[0]
    if len(bad)<=O['faults']:break
a1=''.join(str(int(v)) for v in x)+'|'+','.join(sorted(O['measurements'][i]['id'] for i in bad));print(it,a1)
O=G[1][1]['paired-shares.json'];p=65537;D=[(q['x'],*q['unordered_pair']) for q in O['rows'] if q['unordered_pair']]
def interp(P):
    X=solvep([[pow(x,i,p) for i in range(len(P))] for x,_ in P],[[v] for _,v in P],p);return [q[0] for q in X]
ev=lambda c,x:sum(a*pow(x,i,p) for i,a in enumerate(c))%p
while 1:
    s=random.sample(D,8);S=interp([(x,(a+b)%p) for x,a,b in s])
    bad=[x for x,a,b in D if ev(S,x)!=(a+b)%p]
    if len(bad)<=9:break
good=[q for q in D if q[0] not in bad];Q=interp([(x,a*b%p) for x,a,b in good[:15]]);print(len(bad),all(ev(Q,x)==a*b%p for x,a,b in good))
d=[(sum(S[i]*S[k-i] for i in range(8) if 0<=k-i<8)-4*Q[k])%p for k in range(15)]
l=next(v for v in range(p) if v*v%p==d[14]);R=[0]*8;R[7]=l
for k in range(6,-1,-1):
    t=d[k+7]-sum(R[i]*R[k+7-i] for i in range(k+1,7));R[k]=t*pow(2*l,-1,p)%p
h=pow(2,-1,p);f=[(a+b)*h%p for a,b in zip(S,R)];g=[(a-b)*h%p for a,b in zip(S,R)]
print(all({ev(f,x),ev(g,x)}=={a,b} for x,a,b in good))
f,g=sorted([f,g]);a2='|'.join(','.join(map(str,z)) for z in(f,g,sorted(bad)))
nxt(15,[a1,a2])
