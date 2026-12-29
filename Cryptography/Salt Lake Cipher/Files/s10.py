from h import *
o=get(10)['observations'];p=o['p'];a=o['a'];G=tuple(o['G'])
def add(P,Q):
    if P is None: return Q
    if P[0]==Q[0]:
        if (P[1]+Q[1])%p==0: return None
        l=(3*P[0]**2+a)*pow(2*P[1],-1,p)%p
    else: l=(Q[1]-P[1])*pow(Q[0]-P[0],-1,p)%p
    x=(l*l-P[0]-Q[0])%p
    return (x,(l*(P[0]-x)-P[1])%p)
T={};R=None
for k in range(16000):
    T.setdefault(None if R is None else R,k);R=add(R,G)
r=[T[tuple(P) if P else None] for P in o['points']];print(r);submit(10,r)
