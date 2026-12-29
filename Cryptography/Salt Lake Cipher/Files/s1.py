from h import *
from itertools import combinations
o=D['first_experiment']['observations'];p=o['p'];P=o['pairs']
def null(rows,n):
    r=[x[:] for x in rows];piv=[];k=0
    for c in range(n):
        i=next((i for i in range(k,len(r)) if r[i][c]%p),None)
        if i is None: continue
        r[k],r[i]=r[i],r[k];v=pow(r[k][c],-1,p);r[k]=[a*v%p for a in r[k]]
        for j in range(len(r)):
            if j!=k and r[j][c]: f=r[j][c];r[j]=[(a-f*b)%p for a,b in zip(r[j],r[k])]
        piv.append(c);k+=1
    free=[c for c in range(n) if c not in piv]
    B=[]
    for f in free:
        v=[0]*n;v[f]=1
        for i,c in enumerate(piv): v[c]=-r[i][f]%p
        B.append(v)
    return B
for sub in combinations(range(7),5):
    rows=[]
    for t in sub:
        A,B=P[t]
        for i in range(3):
            for j in range(3):
                row=[0]*9
                for k in range(3):
                    row[3*i+k]+=A[k][j]; row[3*k+j]-=B[i][k]
                rows.append([a%p for a in row])
    N=null(rows,9)
    if N:
        print(sub,len(N))
        v=N[0];inv=pow(v[0],-1,p);S=[a*inv%p for a in v]
        submit(1,S)
