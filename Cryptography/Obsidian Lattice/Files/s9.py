from chain import *; from util import *
import zlib, numpy as np
A,B=load(9)['cryptograms']
o=obs(A)['observations.json'];p=257
def robust(rows,vals,n,maxbad,p):
    while True:
        S=random.sample(range(len(rows)),n)
        x=solve([rows[i] for i in S],[vals[i] for i in S],p)
        if x and sum((sum(a*b for a,b in zip(r,x))-v)%p!=0 for r,v in zip(rows,vals))<=maxbad: return x
rows=[a+[1] for a,b in o['probes']]
M=[robust(rows,[b[j] for a,b in o['probes']],7,5,p) for j in range(6)]
out=[]
for t in o['target']:
    out+=solve([m[:6] for m in M],[t[j]-M[j][6] for j in range(6)],p)
a1=bytes(out).rstrip(b'\0').decode();print(a1,sha(a1)==o['answer_sha256'])
o=obs(B);c=o['impulse-calibration.json'];r=o['shuffled-ring.json']
T=np.array([t[0]+[1] for t in c['trials']]);Y=np.array([t[1] for t in c['trials']]);rng=np.random.default_rng(1)
while True:
    I=rng.choice(len(T),10,replace=False)
    x=np.linalg.lstsq(T[I],Y[I],rcond=None)[0];xi=np.rint(x).astype(int)
    if np.allclose(x,xi,atol=1e-6) and (T@xi!=Y).sum()<=9 and xi[0]==1: break
k=list(xi[:9]);bias=int(xi[9]);S=r['samples']
for rot in range(96):
    for s in (S[rot:]+S[:rot],):
        h=r['history_oldest_first'][:]
        for y in s:
            v=y-bias-sum(k[i]*h[-i] for i in range(1,9));h.append(v)
            if not 0<=v<256: break
        else:
            msg=bytes(int(v) for v in h[8:])
            if zlib.crc32(msg)==r['message_crc32']: a2=msg.decode()+'|'+','.join(map(str,[int(v) for v in k]+[bias]));print(a2)
submit(9,[a1,a2])
