from h import *; from lib import *; from sympy import Matrix
o=get(13)['observations'];p=o['p'];rows=[];b=[]
for M,d in o['probes']:
    S=Matrix(M);dt=int(S.det())%p;A=S.adjugate()
    rows.append([int(A[j,i])%p for i in range(4) for j in range(4)]);b.append((d-dt)%p)
X=solve(rows,b,p);assert X
submit(13,X)
