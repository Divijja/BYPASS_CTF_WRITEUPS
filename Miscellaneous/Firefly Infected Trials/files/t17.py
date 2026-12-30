from t0 import *
import random,itertools
x=data(17);P=x['probes'];n=len(P);print(n,[k for k in x])
X=[sum((a>>j&1)<<k for k,(a,b) in enumerate(P)) for j in range(32)]
Y=[sum((b>>j&1)<<k for k,(a,b) in enumerate(P)) for j in range(32)]
ALL=(1<<n)-1
def pc(v):return bin(v).count('1')
rel={}
for i in range(1,32):
    d=Y[i]^Y[0]
    best=min((min(pc(d^X[a]^X[b]),n-pc(d^X[a]^X[b])),a,b,int(pc(d^X[a]^X[b])>n/2)) for a,b in itertools.combinations(range(32),2))
    assert best[0]<=8,best;rel[i]=best[1:]
common=set(rel[1][:2])&set(rel[2][:2]);assert len(common)==1
p0=common.pop();pi=[p0];c=[0]
for i in range(1,32):
    a,b,k=rel[i];assert p0 in(a,b);pi.append(a+b-p0);c.append(k)
assert len(set(pi))==32
Z=[Y[i]^X[pi[i]]^(ALL if c[i] else 0) for i in range(32)]
par=[int(sum(z>>k&1 for z in Z)>16) for k in range(n)]
rows=[(P[k][0]|1<<32,par[k]) for k in range(n)];random.seed(0)
for it in range(20000):
    try:sol,null=gf2(33,random.sample(rows,36))
    except ValueError:continue
    if not null and sum((pc(sol&m)&1)!=v for m,v in rows)<=17:break
M=sol&0xffffffff;c0=sol>>32
const=[c[i]^c0 for i in range(32)]
def fwd(a):
    q=pc(a&M)&1
    return sum(((a>>pi[i]&1)^q^const[i])<<i for i in range(32))
print('bad',sum(fwd(a)!=b for a,b in P))
tk=[k for k in x if k in('target','targets','words')][0]
def inv(y):
    for q in(0,1):
        a=sum(((y>>i&1)^q^const[i])<<pi[i] for i in range(32))
        if pc(a&M)&1==q:yield a
msg=[list(inv(t)) for t in x[tk]];print([len(m) for m in msg])
a1=b''.join(m[0].to_bytes(4,'little') for m in msg).rstrip(b'\0').decode()
y=data(17,1);W=y['weights']
def half(r):
    for k in range(len(r)+1):
        for s in itertools.combinations(r,k):yield sum(W[i] for i in s),sum((i+1)**3 for i in s),k,s
L={(a,b,k):s for a,b,k,s in half(range(17))}
for a,b,k,s in half(range(17,34)):
    q=(y['sum']-a,y['check']-b,15-k)
    if q in L:a2=','.join(map(str,L[q]+s));break
for z,a in((x,a1),(y,a2)):
    if 'answer_sha256' in z:assert hashlib.sha256(a.encode()).hexdigest()==z['answer_sha256']
answer(17,[a1,a2])
