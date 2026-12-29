from chain import *; from util import *
from fractions import Fraction as Fr
from math import isqrt
import collections
A,B=load(41)['cryptograms']
o=obs(A)['observations.json'];G=collections.defaultdict(list)
for c,t,v in o['tie_points']: G[c].append((t,v))
Q={}
for c,L in G.items():
    best=(0,)
    for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(L,3):
        if len({x1,x2,x3})<3: continue
        d1=Fr(y2-y1,x2-x1);d2=Fr(y3-y2,x3-x2);a=(d2-d1)/(x3-x1);b=d1-a*(x1+x2);k=y1-a*x1*x1-b*x1
        if a<=0 or a.denominator!=1 or b.denominator!=1: continue
        n=sum(a*x*x+b*x+k==y for x,y in L)
        if n>best[0]: best=(n,int(a),int(b),int(k))
        if n>len(L)*.7: break
    Q[c]=best;print(c,best[0],len(L))
ans=[]
for c,v in o['targets']:
    _,a,b,k=Q[c];d=b*b-4*a*(k-v);s=isqrt(d);assert s*s==d
    r=[(-b+sg*s)//(2*a) for sg in (1,-1) if (-b+sg*s)%(2*a)==0];r=[x for x in r if 0<=x<100000];assert len(r)==1,r;ans.append(r[0])
a1=','.join(map(str,ans));print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['preferences.json'];L=o['left_preferences'];R=o['right_preferences'];C=o['costs'];n=9
lr=[{v:i for i,v in enumerate(p)} for p in L];rr=[{v:i for i,v in enumerate(p)} for p in R];best=None
for p in itertools.permutations(range(n)):
    inv=[0]*n
    for i,j in enumerate(p): inv[j]=i
    if any(rr[j][i]<rr[j][inv[j]] for i in range(n) for j in L[i][:lr[i][p[i]]]): continue
    k=(sum(C[i][p[i]] for i in range(n)),p)
    if best is None or k<best: best=k
a2=f'{best[0]}|'+','.join(map(str,best[1]));print(a2)
submit(41,[a1,a2])
