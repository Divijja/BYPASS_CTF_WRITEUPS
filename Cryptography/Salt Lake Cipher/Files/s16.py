from h import *; from lib import *; import random
o=get(16)['observations'];p=o['p'];R=o['rows']
def eqs(x,y,d):
    pw=lambda k:pow(x,k,p)
    dp=lambda k:k*pow(x,k-1,p)%p if k else 0
    e1=[-pw(k) for k in range(5)]+[y*pw(k) for k in range(1,4)]
    e2=[-dp(k) for k in range(5)]+[d*pw(k)+y*dp(k) for k in range(1,4)]
    return [e1,e2],[-y,-d]
while True:
    M=[];b=[]
    for r in random.sample(R,6):
        a,c=eqs(*r);M+=a;b+=c
    v=solve(M,b,p)
    if v:
        good=sum(all(sum(i*j for i,j in zip(e,v))%p==c%p for e,c in zip(*eqs(*r))) for r in R)
        if good>=16: break
submit(16,[v[:5],[1]+v[5:]])
