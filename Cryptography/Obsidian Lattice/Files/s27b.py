from chain import *; from util import *
from sympy import isprime
from sympy.ntheory import sqrt_mod
B=load(27)['cryptograms'][1];o=obs(B);bn=o['bench.json'];m=o['mirrors.json']
p=next(p for p in range(*bn['prime_interval']) if isprime(p) and sum((a*b+c)%p==r for a,b,c,r in bn['register_tests'])>=16)
T=bn['tag_calibration']
for (x,t),(u,w) in itertools.combinations(T,2):
    g=(t-w)*pow(x-u,-1,p)%p;b=(t-g*x)%p
    if sum((g*a+b-c)%p==0 for a,c in T)>=12: break
R=m['rows'];n=m['degree'];e=m['corrupted_pairs']
R=[r for r in R if r['pair']]
X=[(r['tag']-b)*pow(g,-1,p)%p for r in R]
S=bw([(x,sum(r['pair'])%p) for x,r in zip(X,R)],n,e,p);P=bw([(x,r['pair'][0]*r['pair'][1]%p) for x,r in zip(X,R)],2*n,e,p)
s,bad=S;pr=P[0]
D=[0]*(2*n+1)
for i in range(n+1):
    for j in range(n+1): D[i+j]+=s[i]*s[j]
D=[(D[i]-4*pr[i])%p for i in range(2*n+1)]
r=[0]*(n+1);r[n]=sqrt_mod(D[2*n],p)
for i in range(n-1,-1,-1):
    t=D[i+n]-sum(r[j]*r[i+n-j] for j in range(i+1,n));r[i]=t*pow(2*r[n],-1,p)%p
h=(p+1)//2
lo,hi=sorted([[(a+c)*h%p for a,c in zip(s,r)],[(a-c)*h%p for a,c in zip(s,r)]])
j=lambda v:','.join(map(str,v))
a2=f'{p},{g},{b}|{j(lo)}|{j(hi)}|{j(sorted(X[i] for i in bad))}';print(a2,len(bad),len(P[1]))
open('a27b','w').write(a2)
