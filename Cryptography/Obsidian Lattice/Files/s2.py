from chain import *
import numpy as np
A,B=load(2)['cryptograms']
o=obs(A)['observations.json']
T={(s,i,o_):n for s,i,o_,n in o['probes']}; inv={(s,o_):(i,n) for s,i,o_,n in o['probes']}
s=0;r=[]
for y in o['target']: i,s=inv[s,y]; r.append(str(i))
a1=''.join(r); print(a1, hashlib.sha256(a1.encode()).hexdigest()==o['answer_sha256'])
o=obs(B)['network.json']; cal=o['label_calibration']; N=25
perm=[]
for s in range(N):
    sc=[sum(c[1][s]==c[0][j] for c in cal) for j in range(N)]
    perm.append(int(np.argmax(sc))); assert max(sc)>=len(cal)-2,sc
assert len(set(perm))==N
P=np.array([t['probe'] for t in o['probe_tests']]); Y=np.array([t['measured'] for t in o['probe_tests']])
rng=np.random.default_rng(0); adj=np.zeros((N,N),int)
for s in range(N):
    v=perm[s]
    while True:
        I=rng.choice(75,26,replace=False)
        x=np.rint(np.linalg.lstsq(P[I],Y[I,s],rcond=None)[0]).astype(int)
        if set(x)<= {0,1} and x[v]==0 and (P@x!=Y[:,s]).sum()<=6: break
    adj[v]=x
assert (adj==adj.T).all()
a2=','.join(f'V{i:02d}>V{j:02d}' for i in range(N) for j in range(i+1,N) if adj[i,j])+'|'+','.join(map(str,perm))
print(a2)
submit(2,[a1,a2])
