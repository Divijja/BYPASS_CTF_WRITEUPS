from chain import *; from util import *
A,B=load(3)['cryptograms']
o=obs(A)['observations.json'];p=257;pts=o['observations']
while True:
    S=random.sample(pts,9)
    c=solve([[x**i for i in range(9)] for x,y in S],[(y-x**9)%p for x,y in S],p)
    if c and sum((sum(v*x**i for i,v in enumerate(c))+x**9-y)%p!=0 for x,y in pts)<=5:
        break
roots=[x for x in range(p) if (sum(v*x**i for i,v in enumerate(c))+x**9)%p==0]
a1=','.join(map(str,roots));print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['observations.json']
P={a:b for i,a,b in o['probes']};inv={b:a for a,b in P.items()}
a2=','.join(str(inv[t]) for t in o['target']);print(a2,sha(a2)==o['answer_sha256'])
submit(3,[a1,a2])
