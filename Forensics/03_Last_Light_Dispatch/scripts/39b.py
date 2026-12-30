import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(39);e=A['observations'][0]['json'];p=e['p'];Pr=e['probes'];random.seed(1)
def mob(m,x):
    a,b,c,d=m
    if x==p:return a*pow(c,-1,p)%p if c%p else p
    den=(c*x+d)%p
    return p if den==0 else (a*x+b)*pow(den,-1,p)%p
while True:
    t=random.sample(Pr,3);w,N=solve([[x,1,-y*x%p,-y%p] for x,y in t],[0,0,0],p)
    # homogeneous: use nullspace
    if not N:continue
    m=N[0]
    if (m[0]*m[3]-m[1]*m[2])%p==0:continue
    if sum(mob(m,x)!=y for x,y in Pr)<=9:break
a,b,c,d=m;mi=(d,-b%p,-c%p,a)
a1=bytes(mob(mi,y) for y in e['target']);print(a1,hashlib.sha256(a1).hexdigest()==e['answer_sha256'])
fin(39,a1.decode(),binlattice(B['observations'][0]['json']))
