from ac import *; from util import *; from gf2 import *; import itertools
C=folio(14)['cryptograms']
d=C[0]['observations'][0]['json'];n=d['width'];print(d['packing'])
P=d['probes'];model=[]
for i in range(n):
    found=[]
    for pr in (itertools.combinations(range(i),2) if i>=2 else [None]):
        rows=[(x&((1<<i)-1))|(1<<i) for x,y in P]
        rhs=[((y>>i)^(x>>i)^((x>>pr[0])&(x>>pr[1]) if pr else 0))&1 for x,y in P]
        v=solve2(rows,rhs,i+1)
        if v is not None: found.append((pr,v))
    assert len(found)==1,(i,len(found))
    model.append(found[0])
def inv(y):
    x=0
    for i,(pr,v) in enumerate(model):
        f=bin(v&((x&((1<<i)-1))|(1<<i))).count('1')&1
        if pr: f^=(x>>pr[0])&(x>>pr[1])&1
        x|=(((y>>i)^f)&1)<<i
    return x
for order in ('big','little'):
    out=b''.join(inv(y).to_bytes(3,order) for y in d['target']);print(out)
    if check(14,0,out.rstrip(b'\0').decode('latin1')): break
d=C[1]['observations'][0]['json'];p=d['p'];P=d['probes']
h=lambda x:(1,0) if x==p else (x,1)
def row(x,y):
    a,b=h(x);c,dd=h(y);return [a*dd,b*dd,-a*c,-b*c]
while True:
    N=null([row(*r) for r in random.sample(P,3)],4,p)
    if len(N)==1 and sum(sum(a*b for a,b in zip(row(*r),N[0]))%p==0 for r in P)>=len(P)-9: break
a,b,c,dd=N[0]
def back(y):
    u,v=h(y);x=(dd*u-b*v)%p;w=(-c*u+a*v)%p
    return p if w==0 else x*pow(w,-1,p)%p
out=[back(y) for y in d['target']];print(out)
check(14,1,bytes(out).rstrip(b'\0').decode())
