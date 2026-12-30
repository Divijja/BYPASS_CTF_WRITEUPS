from t0 import *
import itertools,random
x=data(11);P=257;pr=x['probes'];print(len(pr))
pairs=list(itertools.combinations(range(7),2))
rows=[[1]+v+[v[i]*v[j]%P for i,j in pairs]+[y] for v,y in pr]
random.seed(0)
for it in range(100000):
    M=[r[:] for r in random.sample(rows,29)];ok=True
    for c in range(29):
        k=next((i for i in range(c,29) if M[i][c]%P),None)
        if k is None:ok=False;break
        M[c],M[k]=M[k],M[c];iv=pow(M[c][c],-1,P);M[c]=[v*iv%P for v in M[c]]
        for i in range(29):
            if i!=c and M[i][c]:
                f=M[i][c];M[i]=[(a-f*b)%P for a,b in zip(M[i],M[c])]
    if not ok:continue
    w=[M[i][29] for i in range(29)]
    if sum(w[8:][i]!=0 for i in range(21))!=8:continue
    bad=sum((sum(a*b for a,b in zip(w,r[:-1]))-r[-1])%P!=0 for r in rows)
    if bad<=18:print(it,bad);break
a1=','.join(map(str,w))
y=data(11,1);S=y['terminals'];L=y['leaf_costs'];n=len(S)
best={}
for l in range(1,n+1):
    for i in range(n-l+1):
        for A in y['symbols']:
            c=[]
            if l==1:c.append((L[A][S[i]],f'{A}({S[i]})'))
            for p,B,C,w_ in y['rules']:
                if p!=A:continue
                for k in range(1,l):
                    u=best.get((i,k,B));v=best.get((i+k,l-k,C))
                    if u and v:c.append((u[0]+v[0]+w_,f'{A}({u[1]},{v[1]})'))
            if c:best[(i,l,A)]=min(c)
r=best[(0,n,y['root'])]
answer(11,[a1,f'{r[0]}|{r[1]}'])
