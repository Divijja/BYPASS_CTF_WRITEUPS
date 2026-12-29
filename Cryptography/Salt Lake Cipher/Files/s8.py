from h import *; from lib import *
o=get(8)['observations'];p=o['p'];A,B,C=o['A'],o['B'],o['C'];n=4
M=[];b=[]
for i in range(n):
    for j in range(n):
        r=[0]*16
        for k in range(n): r[k*4+j]+=A[i][k]; r[i*4+k]-=B[k][j]
        M.append(r);b.append(C[i][j])
submit(8,solve(M,b,p))
