import sys;sys.path.insert(0,'.')
from el import *
from la import *
A,B=load(1);e=A['observations'][0]['json'];p=e['prime'];R=e['rows'];f=e['faults'];a,b=e['numerator_degree']+f,e['denominator_degree']+f
M=[[pow(x,i,p) for i in range(a+1)]+[-y*pow(x,i,p) for i in range(b)] for x,y in R]
s,N=solve(M,[y*pow(x,b,p) for x,y in R],p);P,Q=s[:a+1],s[a+1:]+[1];g=gcd(P,Q,p)
P=divmodp(P,g,p)[0];Q=divmodp(Q,g,p)[0];bad=sorted(x for x,y in R if (ev(P,x,p)-y*ev(Q,x,p))%p);print(len(N),len(P),len(Q),len(bad))
a1=','.join(map(str,P))+'|'+','.join(map(str,Q))+'|'+','.join(map(str,bad))
e=B['observations'][0]['json'];mp=[];tot=0
for j in range(32):
    c=sorted((sum((i>>k&1)^(o>>j&1)^m for i,o in e['probes']),k,m) for k in range(32) for m in(0,1));mp.append(c[0]);tot+=c[0][0]
print(tot,len({c[1] for c in mp}))
t=b''.join(sum(((w>>j&1)^m)<<k for j,(_,k,m) in enumerate(mp)).to_bytes(4,'little') for w in e['target'])
a2=t.decode();print(t,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
json.dump([a1,a2],open('a1.json','w'));print(a1,unlock(2,[a1,a2]) is not None);show(2)
