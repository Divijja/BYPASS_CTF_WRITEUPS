import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np,random
P=load(14)
d=P[0][2]['observations.json'];x=[0]*5;M=1
for t in d['tables']:
    p,R=t['p'],t['rows'];sols=set()
    for it in range(20000):
        S=random.sample(R,5);s=solve_mod([r[:5] for r in S],[r[5] for r in S],p)
        if s and sum(sum(a*b for a,b in zip(r[:5],s))%p==r[5]%p for r in R)==len(R)-3: sols.add(tuple(s))
        if it>3000 and sols: break
    assert len(sols)==1,(p,sols);s=sols.pop()
    for i in range(5): x[i]=x[i]+M*((s[i]-x[i])*pow(M,-1,p)%p)
    M*=p
a1=','.join(map(str,x))
if 'answer_sha256' in d: assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
C=P[1][2]['impulse-calibration.json'];T=C['trials']
A=np.array([t[0][1:]+[1] for t in T],float);b=np.array([t[1]-t[0][0] for t in T],float)
while True:
    I=random.sample(range(len(T)),9)
    try: s=np.linalg.solve(A[I],b[I])
    except: continue
    r=np.round(s)
    if np.max(abs(s-r))>1e-6: continue
    if np.sum(abs(A@r-b)<0.5)==len(T)-C['faults']: break
co=[1]+[int(v) for v in r[:8]];bias=int(r[8])
q=P[1][2]['shuffled-ring.json'];Y=q['samples'];n=len(Y)
for rot in range(n):
    y=Y[rot:]+Y[:rot];h=list(q['history_oldest_first']);ok=True
    for v in y:
        m=v-bias-sum(co[k]*h[-k] for k in range(1,9))
        if not 0<=m<256: ok=False;break
        h.append(m)
    if ok and zlib.crc32(bytes(h[8:]))==q['message_crc32']: a2=bytes(h[8:]).decode()+'|'+','.join(map(str,co+[bias]));print(rot,a2)
open('a14.txt','w').write(a1+'\n'+a2)
