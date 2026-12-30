import sys;sys.path.insert(0,'.')
from el import *
from la import *
from collections import Counter
import itertools
from math import prod
A,B=load(10);c=A['observations'][0]['json'];R=[]
def aff(T,p):
    k=Counter()
    for (x,y),(u,v) in itertools.combinations(T,2):
        if (x-u)%p:
            g=(y-v)*pow(x-u,-1,p)%p;k[g,(y-g*x)%p]+=1
    return k.most_common(1)[0]
cp={r['channel']:r['captured'] for r in c['records']}
for ch in A['observations'][1]['json']['channels']:
    p=ch['modulus'];(g,b),n=aff(ch['test_vectors'],p);assert n==55
    R.append((ch['channel'],p,(cp[ch['channel']]-b)*pow(g,-1,p)%p))
X=set();F=prod(r[1] for r in R)
for bad in itertools.combinations(range(24),5):
    K=[r for i,r in enumerate(R) if i not in bad];M=prod(r[1] for r in K)
    x=sum(r[2]*(M//r[1])*pow(M//r[1],-1,r[1]) for r in K)%M
    if x<1<<150:X.add((x,tuple(R[i][0] for i in bad)))
print(X);(x,bd),=X;print(hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==c['sha256']);a1=f'{x}|'+','.join(sorted(bd))
e=B['observations'][0]['json'];m=B['observations'][1]['json'];ps=[]
for p in range(e['prime_interval'][0],e['prime_interval'][1]+1):
    if all(p%q for q in range(2,258)) and sum((a*b+z)%p==r for a,b,z,r in e['register_tests'])>=16:ps.append(p)
print(ps);p,=ps;(g,b),n=aff(e['tag_calibration'],p);print(g,b,n);gi=pow(g,-1,p)
W=[((r['tag']-b)*gi%p,*r['pair']) for r in m['rows']];d=m['degree'];E=m['corrupted_pairs']
S=bw([(x,(u+v)%p) for x,u,v in W],d+1,E,p);Q=bw([(x,u*v%p) for x,u,v in W],2*d+1,E,p)
q=mul(S,S,p);D=[(a-4*z)%p for a,z in zip(q,Q)];r=psqrt(D,p);h=pow(2,-1,p);r=(r+[0]*9)[:d+1]
f=sorted([[(a+z)*h%p for a,z in zip(S,r)],[(a-z)*h%p for a,z in zip(S,r)]])
bad=sorted(x for x,u,v in W if sorted((u,v))!=sorted(ev(k,x,p) for k in f));print(len(bad))
J=lambda v:','.join(map(str,v));a2=f'{p},{g},{b}|{J(f[0])}|{J(f[1])}|{J(bad)}'
json.dump([a1,a2],open('a10.json','w'));print(a2,unlock(11,[a1,a2]) is not None);show(11)
