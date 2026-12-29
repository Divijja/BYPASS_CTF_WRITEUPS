import sys;sys.path.insert(0,'.')
from lib import *
import random,numpy as np
P=load(30)
D=P[0][2];c=D['control-points.json'];n=int(c['valid_per_frame']);scales=c['scales']
T={'G':((0,1),(1,1),1,(0,0))};
def ap(f,p):
    if f not in T: return tuple(p)
    perm,sg,s,t=T[f];return tuple(s*sg[k]*p[perm[k]]+t[k] for k in range(2))
badc=[]
for f in sorted({t['frame'] for t in c['ties']}):
    L=[t for t in c['ties'] if t['frame']==f];sols=[]
    for perm in((0,1),(1,0)):
      for sg in itertools.product((1,-1),repeat=2):
        for s in scales:
          V=collections.Counter(tuple(t['global'][k]-s*sg[k]*t['local'][perm[k]] for k in range(2)) for t in L)
          sols+=[(perm,sg,s,o) for o,m in V.items() if m==n]
    assert len(sols)==1,(f,sols)
    T[f]=sols[0];badc+=[t['id'] for t in L if ap(f,t['local'])!=tuple(t['global'])]
r=D['surveys.json'];lim=int(r['limit']);want=int(r['valid_ranges'])
St=[(s['id'],ap(s['frame'],s['local']),s['square_range']) for s in r['stations']]
res=set()
for it in range(20000):
    (_,p,d),(_,q,e),(_,u,f)=random.sample(St,3)
    a,b,g=2*(q[0]-p[0]),2*(q[1]-p[1]),d-e+q[0]**2+q[1]**2-p[0]**2-p[1]**2
    h,i,j=2*(u[0]-p[0]),2*(u[1]-p[1]),d-f+u[0]**2+u[1]**2-p[0]**2-p[1]**2
    det=a*i-b*h
    if not det: continue
    x,y=g*i-b*j,a*j-g*h
    if x%det or y%det: continue
    x//=det;y//=det
    if abs(x)>lim or abs(y)>lim: continue
    bad=tuple(sorted(n for n,q,d in St if (q[0]-x)**2+(q[1]-y)**2!=d))
    if len(St)-len(bad)==want: res.add((x,y,bad))
assert len(res)==1,res
x,y,bad=res.pop()
a1='%d,%d|'%(x,y)+','.join(sorted(badc))+'|'+','.join(bad)
d=P[1][2]['observations.json'];p=int(d['p']);F={}
for L in sorted({a for a,b,c in d['probes']}):
    (x0,y0),(x1,y1)=[(b,c) for a,b,c in d['probes'] if a==L][:2]
    g=(y1-y0)*pow(x1-x0,-1,p)%p;h=(y0-g*x0)%p
    assert all((g*b+h)%p==c for a,b,c in d['probes'] if a==L);F[L]=(g,h)
v=int(d['terminal'])
for L in reversed(d['program']): g,h=F[L];v=(v-h)*pow(g,-1,p)%p
a2=str(v);assert hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256']
open('a30.txt','w').write(a1+'\n'+a2);print(len(badc),len(bad),x,y,a2)
