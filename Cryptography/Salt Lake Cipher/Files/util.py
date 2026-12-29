from lib import *; from sympy.ntheory import sqrt_mod
import itertools,random
def psqrt(Dl,deg,p):
    low=next(i for i,v in enumerate(Dl) if v);h2=low//2;assert low%2==0
    r0=sqrt_mod(Dl[low],p,True)[0];D=[0]*(deg+1);D[h2]=r0
    for k in range(1,deg+1-h2):
        acc=sum(D[h2+i]*D[h2+k-i] for i in range(1,k))
        D[h2+k]=(Dl[low+k]-acc)*pow(2*r0,-1,p)%p
    assert pmul(D,D,p)==Dl[:2*deg+1]
    return D
def unpair(R,deg,nbad,p):   # R: list of (x,(a,b))
    n=len(R)
    S=bw([(x,(a+b)%p) for x,(a,b) in R],deg,min(nbad,(n-deg-1)//2),p);P=bw([(x,a*b%p) for x,(a,b) in R],2*deg,min(nbad,(n-2*deg-1)//2),p)
    S=(S+[0]*(deg+1))[:deg+1];P=(P+[0]*(2*deg+1))[:2*deg+1]
    D=psqrt([(a-4*b)%p for a,b in zip(pmul(S,S,p),P)],deg,p)
    i2=pow(2,-1,p)
    A,B=sorted([[(a+b)*i2%p for a,b in zip(S,D)],[(a-b)*i2%p for a,b in zip(S,D)]])
    bad=sorted(x for x,(a,b) in R if sorted([a,b])!=sorted([peval(A,x,p),peval(B,x,p)]))
    return A,B,bad
def afit(pairs,p):   # best v=g*u+b
    best=(0,)
    for (x1,y1),(x2,y2) in itertools.combinations(pairs,2):
        if (x1-x2)%p==0: continue
        g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
        k=sum((g*x+b-y)%p==0 for x,y in pairs)
        if k>best[0]: best=(k,g,b)
    return best
def j(v): return ','.join(map(str,v))
