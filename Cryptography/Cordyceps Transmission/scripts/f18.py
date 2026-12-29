from lib import *
import random
import numpy as np
c=load(18);d=ob(c[0],0);ring=ob(c[0],1);tr=d['trials']
X=np.array([t[0]+[1] for t in tr],float);y=np.array([t[1] for t in tr],float)
rng=np.random.default_rng(0)
A=X[:,1:];z=y-X[:,0]
while True:
    k=rng.choice(len(z),9,replace=False)
    try:w=np.linalg.solve(A[k],z[k])
    except np.linalg.LinAlgError:continue
    wr=np.rint(w)
    if np.abs(w-wr).max()<1e-6 and (np.abs(A@wr-z)>0).sum()<=9:break
h=[1]+[int(v) for v in wr[:8]];bias=int(wr[8]);print(h,bias,[k for k in ring])
S=ring['samples'];N=len(S);found=None
for rot in range(N):
    hist=list(ring['history_oldest_first']);out=[]
    for v in S[rot:]+S[:rot]:
        s=v-bias-sum(h[k]*hist[-k] for k in range(1,9))
        if not 0<=s<128:break
        hist.append(s);out.append(s)
    else:
        m=bytes(out)
        crc=[v for k,v in ring.items() if 'crc' in k][0]
        if zlib.crc32(m)==crc:found=m.decode();break
a=found+'|'+','.join(map(str,h+[bias]))
r=ob(c[1]);P=r['modulus'];o=r['order'];T=r['traces'];print([k for k in r],len(T))
def solve(M):
    M=[a[:] for a in M]
    for col in range(o):
        p=next((i for i in range(col,o) if M[i][col]),None)
        if p is None:return None
        M[col],M[p]=M[p],M[col];v=pow(M[col][col],-1,P);M[col]=[t*v%P for t in M[col]]
        for i in range(o):
            if i!=col and M[i][col]:
                f=M[i][col];M[i]=[(a-f*b)%P for a,b in zip(M[i],M[col])]
    return [M[i][o] for i in range(o)]
nxtv=lambda co,s:sum(a*b for a,b in zip(co,s[::-1][:o]))%P
eq=[t[:o][::-1]+[t[o]] for t in T];random.seed(0)
while True:
    co=solve(random.sample(eq,o))
    if not co:continue
    if sum(nxtv(co,t[:o])==t[o] for t in T)>len(T)*.6:break
def sim(seed,n):
    s=list(seed)
    for _ in range(n):s.append(nxtv(co,s))
    return s
print('mismatch counts',sorted(set(sum(a!=b for a,b in zip(sim(t[:o],len(t)-o),t)) for t in T)))
key=[k for k in r if 'seed' in k][0]
b=','.join(map(str,co))+'|'+','.join(map(str,sim(r[key],32)[o:]))
print(a);print(b)
nxt(18,a,b)
