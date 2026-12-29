from h import *; from sympy.ntheory import sqrt_mod
o=get(19)['observations'];p=o['p'];M=o['M'];E=o['eigenvalues'];n=6
def mm(A,B): return [[sum(A[i][k]*B[k][j] for k in range(n))%p for j in range(n)] for i in range(n)]
R=[[0]*n for _ in range(n)]
for l in E:
    P=[[int(i==j) for j in range(n)] for i in range(n)];den=1
    for m in E:
        if m!=l:
            P=mm(P,[[(M[i][j]-(m if i==j else 0))%p for j in range(n)] for i in range(n)]);den=den*(l-m)%p
    c=min(sqrt_mod(l,p,True))*pow(den,-1,p)
    R=[[(R[i][j]+c*P[i][j])%p for j in range(n)] for i in range(n)]
assert mm(R,R)==M
submit(19,[x for r in R for x in r])
