import sys;sys.path.insert(0,'.')
from lib import *
import random
P=load(37)
d=P[0][2]['spectrum-graph.json'];C=d['costs'];n=len(C);A=[[] for _ in range(n)]
for u,v in d['edges']: A[max(u,v)].append(min(u,v))
suf=[0]*(n+1)
for i in range(n-1,-1,-1): suf[i]=suf[i+1]+min(C[i])
best=[10**9,None];a=[]
def rec(i,c):
    if c+suf[i]>=best[0]: return
    if i==n: best[0]=c;best[1]=a[:];return
    for k in range(4):
        if all(a[j]!=k for j in A[i]): a.append(k);rec(i+1,c+C[i][k]);a.pop()
rec(0,0)
a1='%d|'%best[0]+''.join(map(str,best[1]))
d=P[1][2]['observations.json'];p=int(d['p'])
M={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(M[(s[0],s[1])],s[2]) for s in d['shares']]
ev=lambda f,x:sum(c*pow(x,i,p) for i,c in enumerate(f))%p
while True:
    Sm=random.sample(pts,12)
    f=solve_mod([[pow(x,i,p) for i in range(12)] for x,y in Sm],[y for x,y in Sm],p)
    if f and sum(ev(f,x)!=y for x,y in pts)==9: break
a2=','.join(map(str,f));assert hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256']
print(a1,a2);open('a37.txt','w').write(a1+'\n'+a2)
