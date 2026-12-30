from lib import *
e=json.load(open('n13.txt'))['evidence'][0]['json'];A,B,S,D,I=[e[k] for k in('first','second','substitution','deletion','insertion')]
n,m=len(A),len(B);f={(n,m):(0,'')}
for i in range(n,-1,-1):
    for j in range(m,-1,-1):
        c=[]
        if i<n:x=f[i+1,j];c.append((x[0]+D[A[i]],'D'+x[1]))
        if j<m:x=f[i,j+1];c.append((x[0]+I[B[j]],'I'+x[1]))
        if i<n and j<m:x=f[i+1,j+1];c.append((x[0]+S[A[i]][B[j]],'M'+x[1]))
        if c:f[i,j]=min(c)
a='%d|%s'%f[0,0];print(a);t=unlock(14,a)
if t: open('a13','w').write(a);show(t,24000)
