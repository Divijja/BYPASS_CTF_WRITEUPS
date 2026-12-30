from common import *
from fractions import Fraction
R=load(16);J=obs(R[0],'observations.json');print({k:str(v)[:150] for k,v in J.items() if k!='records'})
cell={}
for st,rot,f in J['records']:
    n=len(f);r=rot%n;o=f[-r:]+f[:-r] if r else f
    for i,v in enumerate(o):
        j=(st+i)%101;assert cell.get(j,v)==v;cell[j]=v
req=next(v for k,v in J.items() if k not in('records','answer_sha256') and isinstance(v,list))
a1=','.join(str(cell[i]) for i in req);print(a1)
J=obs(R[1],'observations.json');print({k:str(v)[:200] for k,v in J.items() if k!='tie_points'})
G=collections.defaultdict(list)
for c,t,l in J['tie_points']: G[c].append((t,l))
M={}
for c,P in G.items():
    best=None
    for tri in itertools.combinations(P,3):
        (x0,y0),(x1,y1),(x2,y2)=tri
        if len({x0,x1,x2})<3: continue
        d1=Fraction(y1-y0,x1-x0);d2=Fraction(y2-y1,x2-x1);a=(d2-d1)/(x2-x0);b=d1-a*(x0+x1);k=y0-a*x0*x0-b*x0
        if a>0 and a.denominator==b.denominator==k.denominator==1:
            s=sum(a*x*x+b*x+k==y for x,y in P)
            if not best or s>best[0]: best=(s,int(a),int(b),int(k))
    M[c]=best;print(c,best[0],len(P))
res=[]
for c,l in J['targets']:
    _,a,b,k=M[c];D=b*b-4*a*(k-l);s=math.isqrt(D);assert s*s==D
    z=[(-b+e*s)//(2*a) for e in(1,-1) if (-b+e*s)%(2*a)==0];z=[t for t in z if 0<=t<100000];assert len(z)==1;res.append(z[0])
a2=','.join(map(str,res));print(a2)
advance(16,[a1,a2])
