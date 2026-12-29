from chain import *; from util import *
import collections
from fractions import Fraction as Fr
from math import isqrt
A,B=load(49)['cryptograms']
o=obs(A);c=o['card.json']
m,b=next((m,b) for m in range(1,256,2) for b in range(256) if sum((m*x+b)%256==y for x,y in c['calibration'])>=len(c['calibration'])-6)
data=base64.b64decode(o['capture.bin']);inv=pow(m,-1,256);prev=c['initial_feedback'];out=bytearray()
for y in data: out.append(((y-b)*inv%256)^prev);prev=y
print(sha(bytes(out))==c['archive_sha256']);a1=out[256:304].decode();print(a1)
o=obs(B)['observations.json'];G=collections.defaultdict(list)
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
a2=','.join(map(str,ans));print(a2,sha(a2)==o['answer_sha256'])
submit(49,[a1,a2])
