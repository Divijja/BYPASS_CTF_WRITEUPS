from h import *; from lib import *; from itertools import combinations
o=get(9)['observations'];p=o['p'];P=o['probes']
h=lambda x:(1,0) if x==p else (x,1)
for sub in combinations(P,10):
    rows=[]
    for x,y in sub:
        a,b=h(x);c,d=h(y);rows.append([a*d,b*d,-a*c,-b*c])
    N=null(rows,4,p)
    if N: break
a,b,c,d=N[0]
def mm(X,Y): return [[sum(X[i][k]*Y[k][j] for k in range(2))%p for j in range(2)] for i in range(2)]
M=[[a,b],[c,d]];R=[[1,0],[0,1]];n=o['steps']
while n:
    if n&1:R=mm(R,M)
    M=mm(M,M);n>>=1
out=[]
for t in o['target']:
    x,y=h(t);u=(R[0][0]*x+R[0][1]*y)%p;v=(R[1][0]*x+R[1][1]*y)%p
    out.append(p if v==0 else u*pow(v,-1,p)%p)
print(out);submit(9,out)
