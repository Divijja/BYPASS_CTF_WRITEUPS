from chain import *; from util import *
import numpy as np
A,B=load(15)['cryptograms']
o=obs(A)['samples.json'];R=o['rows'];Y=np.array([r['output'] for r in R]);rng=np.random.default_rng(0)
def search():
    mats={}
    for i,j in itertools.combinations(range(6),2):
        mats[i,j]=np.array([[1]+r['features']+[r['features'][i]*r['features'][j]] for r in R])
    for it in range(3000):
        for (i,j),M in mats.items():
            I=rng.choice(44,8,replace=False)
            if abs(np.linalg.det(M[I]))<.5: continue
            x=np.rint(np.linalg.solve(M[I],Y[I])).astype(int)
            if (M@x!=Y).sum()==o['corrupt_rows'] and np.abs(x).max()<=o['bound'] and x[7]: return i,j,x,M
i,j,x,M=search()
a1=f"{i},{j}|"+','.join(map(str,x))+'|'+','.join(sorted(r['id'] for r,b in zip(R,M@x!=Y) if b));print(a1)
o=obs(B)['recurrence.json'];p=o['modulus'];T=o['traces']
rows=[t[:11][::-1] for t in T];v=[t[11] for t in T]
while True:
    S=random.sample(range(70),11);c=solve([rows[k] for k in S],[v[k] for k in S],p)
    if c and sum(sum(a*b for a,b in zip(r,c))%p==y for r,y in zip(rows,v))>=50: break
def run(s,n):
    s=s[:]
    for _ in range(n): s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
    return s
for t in T: assert sum(a!=b for a,b in zip(run(t[:11],7),t))==1
a2=','.join(map(str,c))+'|'+','.join(map(str,run(o['terminal_seed'],32)[11:]));print(a2[:80])
submit(15,[a1,a2])
