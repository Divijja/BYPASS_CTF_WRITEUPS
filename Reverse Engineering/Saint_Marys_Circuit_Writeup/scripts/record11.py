from lib import *
import random
G=files(11);O=G[0][1]['fractional.json'];p=65537;R=O['rows']
ev=lambda c,x:sum(a*pow(x,i,p) for i,a in enumerate(c))%p
while 1:
    s=random.sample(R,10)
    X=solvep([[pow(x,i,p) for i in range(6)]+[-y*pow(x,i,p)%p for i in range(4)] for x,y in s],[[y*pow(x,4,p)%p] for x,y in s],p)
    if not X:continue
    v=[q[0] for q in X];N=v[:6];D=v[6:]+[1]
    bad=[x for x,y in R if ev(N,x)!=y*ev(D,x)%p]
    if len(bad)<=14:break
print(len(bad));a1='|'.join(','.join(map(str,z)) for z in(N,D,sorted(bad)));print(a1)
O=G[1][1]['recurrence.json'];T=O['traces']
def run(c,s,n):
    s=list(s)
    for _ in range(n):s.append(sum(a*b for a,b in zip(c,s[:-12:-1]))%p)
    return s[11:]
while 1:
    s=random.sample(T,11);X=solvep([t[:11][::-1] for t in s],[[t[11]] for t in s],p)
    if not X:continue
    c=[q[0] for q in X]
    e=[sum(a!=b for a,b in zip(run(c,t[:11],7),t[11:])) for t in T]
    if e.count(1)>len(T)//2:break
print(e);a2=','.join(map(str,c))+'|'+','.join(map(str,run(c,O['terminal_seed'],O['forecast_count'])))
nxt(11,[a1,a2])
