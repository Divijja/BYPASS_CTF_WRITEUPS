from lib import *
import random,itertools
c=load(7);s=ob(c[0]);pr=s['probes'];par=lambda v:bin(v).count('1')&1
tk=[k for k in s if k not in('probes','answer_sha256')][0]
rel=[]
for j in range(1,32):
    best=min((sum(((x>>a^x>>b^y^y>>j)&1)!=k for x,y in pr),a,b,k) for a,b in itertools.combinations(range(32),2) for k in (0,1))
    rel.append(best)
p0=set(range(32))
for _,a,b,k in rel:p0&={a,b}
p0=p0.pop();pi=[p0]+[({a,b}-{p0}).pop() for _,a,b,k in rel];rc=[0]+[r[3] for r in rel]
assert len(set(pi))==32
def solve(sample):
    piv={}
    for x,y in sample:
        v=x|1<<32;r=(y^x>>p0)&1
        for p,(pv,pr_) in piv.items():
            if v>>p&1:v^=pv;r^=pr_
        if not v:continue
        p=v.bit_length()-1
        for q in piv:
            if piv[q][0]>>p&1:piv[q]=(piv[q][0]^v,piv[q][1]^r)
        piv[p]=(v,r)
    return sum(1<<p for p,(v,r) in piv.items() if r),len(piv)
random.seed(0)
for it in range(200000):
    w,n=solve(random.sample(pr,36))
    if n<33:continue
    bad=sum(par((x|1<<32)&w)!=((y^x>>p0)&1) for x,y in pr)
    if bad<=17:break
print(len(pr),bad)
out=b''
for y in s[tk]:
    sol=[]
    for P in (0,1):   # P includes the constant of output bit 0
        x=0
        for j in range(32):x|=((y>>j^P^rc[j])&1)<<pi[j]
        if par((x|1<<32)&w)==P:sol.append(struct.pack('<I',x))
    print(sol) if len(sol)!=1 else None
    out+=sol[0]
a=out.rstrip(b'\0').decode()
d=ob(c[1]);print([k for k in d])
S=d['states'];n=len(S);T=d['transition_cost'];Em=d['emission_cost'];obs=d['observations'] if 'observations' in d else d['symbols']
al=d.get('alphabet')
if isinstance(obs,str):obs=[al.index(ch) for ch in obs]
idx=lambda v:S.index(v) if isinstance(v,str) else v
start,term=idx(d['start']),idx(d['terminal'])
N=len(obs);V=[[10**9]*n for _ in range(N)]
V[N-1][term]=0
for t in range(N-2,-1,-1):
    for i in range(n):V[t][i]=min(T[i][j]+Em[j][obs[t+1]]+V[t+1][j] for j in range(n))
prev=start;path='';tot=0
for t in range(N):
    cost,j=min((T[prev][j]+Em[j][obs[t]]+V[t][j],j) for j in range(n))
    if t==0:tot=cost
    path+=S[j];prev=j
b=f'{tot}|{path}'
print(a,b);nxt(7,a,b)
