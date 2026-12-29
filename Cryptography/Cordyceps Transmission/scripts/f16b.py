from lib import *
c=load(16);d=ob(c[1]);x=d['first'];y=d['second'];n,m=len(x),len(y)
V=[[None]*(m+1) for _ in range(n+1)];V[n][m]=(0,'')
for i in range(n,-1,-1):
    for j in range(m,-1,-1):
        if i==n and j==m:continue
        o=[]
        if i<n:o.append((V[i+1][j][0]+d['deletion'][x[i]],'D'+V[i+1][j][1]))
        if j<m:o.append((V[i][j+1][0]+d['insertion'][y[j]],'I'+V[i][j+1][1]))
        if i<n and j<m:o.append((V[i+1][j+1][0]+d['substitution'][x[i]][y[j]],'M'+V[i+1][j+1][1]))
        V[i][j]=min(o)
b=f'{V[0][0][0]}|{V[0][0][1]}';print(b)
nxt(16,open('a16.txt').read(),b)
