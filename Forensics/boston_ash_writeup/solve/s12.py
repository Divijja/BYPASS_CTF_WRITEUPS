import sys,json,hashlib,random,itertools;sys.path.append('.');import L,lib
from fractions import Fraction as Fr
from math import isqrt
from collections import defaultdict
P=L.load(12);j=json.loads(P[0][1]['observations.json']);G=defaultdict(list)
for c,t,y in j['tie_points']:G[c].append((t,y))
fit={}
def quad(pts):
    (x1,y1),(x2,y2),(x3,y3)=pts
    if len({x1,x2,x3})<3:return None
    d1=Fr(y2-y1,x2-x1);d2=Fr(y3-y2,x3-x2);a=(d2-d1)/(x3-x1);b=d1-a*(x1+x2);return a,b,y1-a*x1*x1-b*x1
for c,p in G.items():
    best=max(((sum(q[0]*t*t+q[1]*t+q[2]==y for t,y in p),q) for s in itertools.combinations(p,3) if (q:=quad(s)) and q[0]>0 and all(v.denominator==1 for v in q)),key=lambda z:z[0])
    print(c,best[0],len(p));fit[c]=best[1]
res=[]
for c,y in j['targets']:
    a,b,cc=[int(v) for v in fit[c]];d=b*b-4*a*(cc-y);r=isqrt(d)
    sol={t for s in (r,-r) if r*r==d and (-b+s)%(2*a)==0 and 0<=(t:=(-b+s)//(2*a))<100000};assert len(sol)==1,sol;res.append(sol.pop())
a0=','.join(map(str,res));assert hashlib.sha256(a0.encode()).hexdigest()==j['answer_sha256']
F=P[1][1];cap=json.loads(F['captures.json']);ch=json.loads(F['channel-calibration.json'])
cal={x['channel']:x for x in ch['channels']};R=[];nf=int(ch['faults_per_channel'])
for x in cap['records']:
    c=cal[x['channel']];p=c['modulus'];g,b=lib.ransac([[u,1,v] for u,v in c['test_vectors']],2,p,nf)
    R.append((x['channel'],p,(x['captured']-b)*pow(g,-1,p)%p))
print(len(R))
def crt(s):
    v,m=0,1
    for _,p,r in s:v+=m*((r-v)*pow(m,-1,p)%p);m*=p
    return v,m
rng=random.Random(1);lim=1<<int(cap['bit_limit'])
while True:
    rng.shuffle(R);s=[];m=1
    for x in R:
        s.append(x);m*=x[1]
        if m>=lim:break
    v,_=crt(s)
    if v<lim and hashlib.sha256(v.to_bytes(19,'big')).hexdigest()==cap['sha256']:break
bad=sorted(c for c,p,r in R if v%p!=r);print(bad)
L.save(12,a0+'\n'+f'{v}|'+','.join(bad))
