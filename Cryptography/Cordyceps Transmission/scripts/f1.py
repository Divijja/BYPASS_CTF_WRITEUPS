import json,random,itertools,hashlib
import numpy as np
r=json.load(open('r1.json'))['cryptograms']
P=257;INF=257
d=r[0]['observations'][0]['json']
def mob(m,x):
    a,b,c,e=m
    if x==INF:n,dd=a,c
    else:n,dd=(a*x+b)%P,(c*x+e)%P
    if dd==0:return INF
    return n*pow(dd,-1,P)%P
def nullvec(A,n):
    A=[a[:] for a in A];rk=0;piv=[]
    for c in range(n):
        pr=next((i for i in range(rk,len(A)) if A[i][c]),None)
        if pr is None:continue
        A[rk],A[pr]=A[pr],A[rk];inv=pow(A[rk][c],-1,P);A[rk]=[a*inv%P for a in A[rk]]
        for i in range(len(A)):
            if i!=rk and A[i][c]:
                f=A[i][c];A[i]=[(a-f*b)%P for a,b in zip(A[i],A[rk])]
        piv.append(c);rk+=1
    free=[c for c in range(n) if c not in piv]
    if len(free)!=1:return None
    v=[0]*n;v[free[0]]=1
    for i,c in enumerate(piv):v[c]=-A[i][free[0]]%P
    return v
def row(x,y):
    if x==INF: return [1,0,-y,0] if y!=INF else [0,0,1,0]
    if y==INF: return [0,0,x,1]
    return [x,1,-x*y%P,-y%P]
random.seed(1)
while True:
    m=nullvec([row(*p) for p in random.sample(d['probes'],3)],4)
    if m and (m[0]*m[3]-m[1]*m[2])%P and sum(mob(m,x)==y for x,y in d['probes'])>=32:break
a,b,c,e=m
inv=(e,-b%P,-c%P,a)
ans1=bytes(mob(inv,y) for y in d['target'])
print(ans1,hashlib.sha256(ans1).hexdigest()==d['answer_sha256'])
s=r[1]['observations'][0]['json'];rows=s['rows']
X=np.array([x['features'] for x in rows]);y=np.array([x['output'] for x in rows])
rng=np.random.default_rng(0);sols=set()
for i,j in itertools.combinations(range(6),2):
    M=np.c_[np.ones(len(X)),X,X[:,i]*X[:,j]]
    for t in range(1500):
        k=rng.choice(len(X),8,replace=False)
        try:w=np.linalg.solve(M[k],y[k])
        except np.linalg.LinAlgError:continue
        wr=np.rint(w)
        if np.abs(w-wr).max()>1e-6 or np.abs(wr).max()>s['bound']:continue
        bad=[rows[q]['id'] for q in np.nonzero(M@wr!=y)[0]]
        if len(bad)==14:
            sols.add(f"{i},{j}|{','.join(str(int(v)) for v in wr)}|{','.join(sorted(bad))}")
print(sols)
exec(open('t.py').read().split("open('r1.json'")[0])
prev=ans1+b'\n'+sols.pop().encode()
p=dec(2,prev); open('r2.json','wb').write(p)
