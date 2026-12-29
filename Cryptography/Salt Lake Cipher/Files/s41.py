from h import *; from lib import *
o=get(41)['observations'];p=o['p'];A=o['A'];y=o['output'];n=5
D=[[sum(A[i][k]*A[j][k] for k in range(n))%p for j in range(n)] for i in range(n)]
v=solve(D,y,p);print(len(null(D,n,p)));submit(41,[v,sum(a*b for a,b in zip(v,y))%p])
