from h import *; from lib import *; from itertools import combinations
o=get(14)['observations'];p=o['p'];d=o['d'];R=o['rows']
def m(a,b): return ((a[0]*b[0]+d*a[1]*b[1])%p,(a[0]*b[1]+a[1]*b[0])%p)
for sub in combinations(R,14):
    M=[];rhs=[]
    for x,y in sub:
        r0=[];r1=[];pw=(1,0)
        for k in range(7):
            r0+=[pw[0],d*pw[1]%p];r1+=[pw[1],pw[0]];pw=m(pw,x)
        M+=[r0,r1];rhs+=y
    v=solve(M,rhs,p)
    if v: submit(14,[v[i:i+2] for i in range(0,14,2)]);break
