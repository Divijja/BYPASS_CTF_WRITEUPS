from h import *; from lib import *; from sympy.ntheory import sqrt_mod
o=get(37)['observations'];p=o['p'];S,T=o['S'],o['T']
T=T+[0]*(11-len(T));Dl=[(a-4*b)%p for a,b in zip(pmul(S,S,p),T)]
low=next(i for i,v in enumerate(Dl) if v);assert low%2==0;h2=low//2
out=None
for s0 in sqrt_mod(Dl[low],p,True):
    d=[0]*6;d[h2]=s0
    for k in range(1,6-h2):
        acc=sum(d[h2+i]*d[h2+k-i] for i in range(1,k))
        d[h2+k]=(Dl[low+k]-acc)*pow(2*s0,-1,p)%p
    if pmul(d,d,p)!=Dl: continue
    A=[(a+b)*pow(2,-1,p)%p for a,b in zip(S,d)];B=[(a-b)*pow(2,-1,p)%p for a,b in zip(S,d)]
    if A[0]==o['A0']: out=[A,B]
print(out);submit(37,out)
