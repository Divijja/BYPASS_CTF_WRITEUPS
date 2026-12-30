from lib import *
from collections import Counter,defaultdict
import itertools
def chk(s,O):return hashlib.sha256(s.encode()).hexdigest()==O['answer_sha256']
G=files(7);O=G[0][1]['observations.json'];R=[]
for a in range(251):
  for P in range(5,11):
    C2=[Counter() for _ in range(P)]
    for m,c in O['probes']:
        for i in range(1,len(m)):C2[i%P][(c[i]-m[i]-a*c[i-1])%251]+=1
    mc=[x.most_common(1)[0] for x in C2];R.append((sum(map(lambda x:sum(x.values()),C2))-sum(x[1] for x in mc),P,a,[x[0] for x in mc]))
R.sort();print(R[:3]);_,P,a,k=R[0]
z=Counter((c[0]-m[0]-k[0])%251 for m,c in O['probes']).most_common(3);print(z);z=z[0][0]
t=O['target'];b=bytes((t[i]-k[i%P]-(a*t[i-1] if i else z))%251 for i in range(len(t)));a1=b.decode();print(a1,chk(a1,O))
O=G[1][1]['observations.json'];p=O['p'];key=next(q for q in O if isinstance(O[q],str) and q!='answer_sha256');print(O.keys(),key)
D=defaultdict(list)
for l,x,y in O['probes']:D[l].append((x,y))
M={};bad=0
for l,L in D.items():
    best=(99,)
    for i in range(5):
        for j in range(5):
            if i==j:continue
            for (x,y),(u,v) in itertools.combinations(L,2):
                if (x[j]-u[j])%p==0:continue
                d1=y[i]-x[i];d2=v[i]-u[i];A=(d1-d2)*pow(x[j]-u[j],-1,p)%p
                if not A:continue
                B=(d1-A*x[j])%p
                e=sum([ (w[q]+(A*w[j]+B if q==i else 0))%p for q in range(5)]!=s for w,s in L)
                best=min(best,(e,i,j,A,B))
    M[l]=best[1:];bad+=best[0]
print(M,bad,{l:len(L) for l,L in D.items()})
r=list(O['terminal'])
for l in reversed(O[key]):i,j,A,B=M[l];r[i]=(r[i]-A*r[j]-B)%p
a2=','.join(map(str,r));print(a2,chk(a2,O))
nxt(7,[a1,a2])
