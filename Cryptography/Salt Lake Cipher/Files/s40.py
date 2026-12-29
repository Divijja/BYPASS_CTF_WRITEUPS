from h import *; from lib import *
o=get(40)['observations'];p=o['p'];A,B,C=o['A'],o['B'],o['C'];n=5
M=[];b=[]
for i in range(n):
    for j in range(n):
        r=[0]*25
        for k in range(n): r[k*n+j]+=A[i][k]; r[i*n+k]+=B[k][j]
        M.append(r);b.append(C[i][j])
X=solve(M,b,p)
try: submit(40,X)
except AssertionError: submit(40,[X[i:i+n] for i in range(0,25,n)])
