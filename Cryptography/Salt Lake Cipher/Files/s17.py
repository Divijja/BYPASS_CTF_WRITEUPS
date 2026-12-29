from h import *; from lib import *; import random
o=get(17)['observations'];p=o['p'];R=o['rows']
def cons(s,t):
    X=list(s);u,v,w=t
    rows=[[w*a for a in X]+[0]*3+[-u*a for a in X],[0]*3+[w*a for a in X]+[-v*a for a in X],
          [v*a for a in X]+[-u*a for a in X]+[0]*3]
    return [[x%p for x in r] for r in rows]
while True:
    M=sum((cons(*r) for r in random.sample(R,4)),[])
    N=null(M,9,p)
    if len(N)!=1 or not N[0][8]: continue
    H=[a*pow(N[0][8],-1,p)%p for a in N[0]]
    good=sum(all(sum(i*j for i,j in zip(e,H))%p==0 for e in cons(*r)) for r in R)
    if good>=18: break
submit(17,H)
