import sys;sys.path.insert(0,'.')
from lib import *
import random
P=load(32)
d=P[0][2]['observations.json'];p=int(d['p']);O=d['observations']
while True:
    S=random.sample(O,9)
    s=solve_mod([[pow(x,i,p) for i in range(9)] for x,y in S],[(y-pow(x,9,p))%p for x,y in S],p)
    if s is None: continue
    f=s+[1];ev=lambda x:sum(c*pow(x,i,p) for i,c in enumerate(f))%p
    if sum(ev(x)!=y%p for x,y in O)==5: break
a1=','.join(str(x) for x in range(p) if ev(x)==0);assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
d=P[1][2]['placement.json'];D=d['distance'];C=d['placement'];W=d['interaction'];n=11
minrow=[min(v for v in r if v is not None) for r in C]
suf=[sum(minrow[i:]) for i in range(n+1)]
best=[10**18,None]
def rec(i,used,asg,cost):
    if cost+suf[i]>best[0]: return
    if i==n:
        if cost<best[0]: best[0]=cost;best[1]=[list(asg)]
        else: best[1].append(list(asg))
        return
    cand=[]
    for s in range(n):
        if not used>>s&1 and C[i][s] is not None:
            cand.append((C[i][s]+sum(W[i][j]*D[s][asg[j]] for j in range(i)),s))
    for c,s in sorted(cand):
        asg.append(s);rec(i+1,used|1<<s,asg,cost+c);asg.pop()
rec(0,0,[],0);assert len(best[1])==1
a2=','.join(map(str,best[1][0]))+'|%d'%best[0]
print(a1,a2);open('a32.txt','w').write(a1+'\n'+a2)
