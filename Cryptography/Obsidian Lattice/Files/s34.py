from chain import *; from util import *
A,B=load(34)['cryptograms']
o=obs(A)['alignment.json'];a=o['first'];b=o['second'];S=o['substitution'];D=o['deletion'];I=o['insertion']
T=[[None]*(len(b)+1) for _ in range(len(a)+1)];T[len(a)][len(b)]=(0,'')
for i in range(len(a),-1,-1):
    for j in range(len(b),-1,-1):
        c=[]
        if i<len(a) and j<len(b): r=T[i+1][j+1];c.append((r[0]+S[a[i]][b[j]],'M'+r[1]))
        if i<len(a): r=T[i+1][j];c.append((r[0]+D[a[i]],'D'+r[1]))
        if j<len(b): r=T[i][j+1];c.append((r[0]+I[b[j]],'I'+r[1]))
        if c: T[i][j]=min(c)
a1=f'{T[0][0][0]}|{T[0][0][1]}';print(a1)
o=obs(B)['observations.json'];p=o['p']
M={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(M[u,v],y) for u,v,y in o['shares']]
c,bad=bw(pts,11,9,p);a2=','.join(map(str,c));print(len(bad),sha(a2)==o['answer_sha256'])
submit(34,[a1,a2])
