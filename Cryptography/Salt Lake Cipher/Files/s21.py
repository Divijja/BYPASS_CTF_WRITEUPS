from h import *; from lib import *
o=get(21)['observations'];p=o['p'];A,B,U,V=(o[k] for k in 'ABUV');n=6
M=[];b=[]
for L,R,C in ((A,B,U),(B,A,V)):
    for i in range(n):
        for j in range(n):
            M.append([L[i][k]*R[l][j]%p for k in range(n) for l in range(n)]);b.append(C[i][j])
X=solve(M,b,p);print(len(null(M,36,p)))
try: submit(21,X)
except AssertionError: submit(21,[X[i:i+6] for i in range(0,36,6)])
