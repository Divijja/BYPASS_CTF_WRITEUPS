from h import *
o=get(44)['observations'];p=o['p'];A,B,Dm=o['A'],o['B'],o['D'];n=6
R=[[(Dm[i][j]-sum(A[i][k]*B[k][j] for k in range(n)))%p for j in range(n)] for i in range(n)]
v=R[0];j=next(j for j in range(n) if v[j]);u=[R[i][j]*pow(v[j],-1,p)%p for i in range(n)]
assert all(R[i][k]==u[i]*v[k]%p for i in range(n) for k in range(n))
submit(44,[u,v])
