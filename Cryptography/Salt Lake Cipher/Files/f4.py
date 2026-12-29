from ac import *; from lib import *; import random
C=folio(4)['cryptograms']
d=C[0]['observations'][0]['json'];n=20;T=d['traces'];mf=d['max_faults_per_output_bit']
rows=[[(x>>i)&1 for i in range(n)]+[1] for x,y in T]
def pm(r): return sum(b<<i for i,b in enumerate(r))
RM=[pm(r) for r in rows]
M=[];K=[]
for o in range(n):
    rhs=[(y>>o)&1 for x,y in T]
    while True:
        s=random.sample(range(len(T)),21)
        v=solve([rows[i] for i in s],[rhs[i] for i in s],2)
        if v is None: continue
        m=pm(v)
        if sum((bin(RM[i]&m).count('1')&1)!=rhs[i] for i in range(len(T)))<=mf: break
    M.append(v[:n]);K.append(v[n])
assert not null(M,n,2)
out=[]
for y in d['capture']:
    x=solve(M,[((y>>i)&1)^K[i] for i in range(n)],2);out.append('%05x'%pm(x))
check(4,0,','.join(out))
d=C[1]['observations'][0]['json'];B=d['bases']
def digs(v):
    r=[]
    for b in B: r.append(v%b);v//=b
    return r
P=[(digs(v),e) for v,e in d['probes']]
perm=[[i for i in range(len(B)) if all(x[i]==e[j] for x,e in P)] for j in range(len(B))];print(perm)
x=[0]*len(B)
for j in range(len(B)): x[perm[j][0]]=d['target'][j]
v=0
for b,a in zip(B[::-1],x[::-1]): v=v*b+a
check(4,1,str(v))
