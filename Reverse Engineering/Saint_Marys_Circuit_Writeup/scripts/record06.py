from lib import *
import random
G=files(6);O=G[0][1]['observations.json'];r=[int(x) for x in O['terminal']]
for i,j,c in reversed(O['operations']):r[i]-=c*r[j]**2
a1=','.join(map(str,r));print(a1,hashlib.sha256(a1.encode()).hexdigest()==O['answer_sha256'])
O=G[1][1]['observations.json'];p=O['p'];pr=O['probes']
def solve(A,B): # A X = B mod p
    n=len(A);M=[list(a)+list(b) for a,b in zip(A,B)]
    for c in range(n):
        q=next((i for i in range(c,n) if M[i][c]%p),None)
        if q is None:return None
        M[c],M[q]=M[q],M[c];v=pow(M[c][c],-1,p);M[c]=[x*v%p for x in M[c]]
        for i in range(n):
            if i!=c and M[i][c]:
                f=M[i][c];M[i]=[(x-f*y)%p for x,y in zip(M[i],M[c])]
    return [m[n:] for m in M]
while 1:
    s=random.sample(pr,7);X=solve([a+[1] for a,b in s],[b for a,b in s])
    if not X:continue
    bad=sum([sum(u*X[k][j] for k,u in enumerate(a+[1]))%p for j in range(6)]!=b for a,b in pr)
    if bad<=5:break
print(bad);m=[]
At=[[X[k][j] for k in range(6)] for j in range(6)]
for t in O['target']:m+=[q[0] for q in solve(At,[[(t[j]-X[6][j])%p] for j in range(6)])]
print(m);a2=bytes(m).rstrip(b'\0').decode();print(a2,hashlib.sha256(a2.encode()).hexdigest()==O['answer_sha256'])
nxt(6,[a1,a2])
