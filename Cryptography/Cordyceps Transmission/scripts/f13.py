from lib import *
import itertools,random
c=load(13);cap=ob(c[0],0);cal=ob(c[0],1)
C={}
for ch in cal['channels']:
    p=ch['modulus'];V=ch['test_vectors']
    for (x,y),(u,v) in itertools.combinations(V,2):
        if (x-u)%p==0:continue
        g=(y-v)*pow(x-u,-1,p)%p;b=(y-g*x)%p
        if g and sum((g*i+b)%p!=o for i,o in V)<=2:break
    C[ch['channel']]=(p,g,b)
res={r['channel']:(C[r['channel']][0],(r['captured']-C[r['channel']][2])*pow(C[r['channel']][1],-1,C[r['channel']][0])%C[r['channel']][0]) for r in cap['records']}
ids=sorted(res);print(len(ids),[k for k in cap])
random.seed(0)
while True:
    random.shuffle(ids);x=0;m=1
    for i in ids:
        p,r=res[i];x+=m*((r-x)*pow(m,-1,p)%p);m*=p
        if m>=2**150:break
    if x>=2**150:continue
    bad=sorted(i for i in ids if x%res[i][0]!=res[i][1])
    if len(bad)==5:break
a=f"{x}|{','.join(bad)}"
h=[v for k,v in cap.items() if 'sha' in k]
if h:print(hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==h[0])
s=ob(c[1]);P=257;pr=s['probes']
def solve(A,n):
    r=[a[:] for a in A]
    for col in range(n):
        p=next(i for i in range(col,len(r)) if r[i][col]);r[col],r[p]=r[p],r[col];v=pow(r[col][col],-1,P);r[col]=[t*v%P for t in r[col]]
        for i in range(len(r)):
            if i!=col and r[i][col]:
                f=r[i][col];r[i]=[(a-f*b)%P for a,b in zip(r[i],r[col])]
    bad=sum(1 for i in range(n,len(r)) if r[i][n]);print('inconsistent',bad)
    return [r[i][n] for i in range(n)]
k=solve([[x[(j-i)%17] for i in range(17)]+[y[j]] for x,y in pr for j in range(17)],17)
o=[]
tg=s['target'];blocks=tg if isinstance(tg[0],list) else [tg]
for y in blocks:o+=solve([[k[(j-i)%17] for i in range(17)]+[y[j]] for j in range(17)],17)
b=bytes(o).rstrip(b'\0').decode();print(a,b,hashlib.sha256(b.encode()).hexdigest()==s['answer_sha256'])
nxt(13,a,b)
