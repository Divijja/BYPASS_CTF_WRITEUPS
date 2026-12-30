from t0 import *
import itertools
x=data(12);P=x['probes'];models=[]
for i in range(24):
    found=[]
    for q in (itertools.combinations(range(i),2) if i>=2 else [None]):
        eqs=[]
        for a,b in P:
            m=(a&((1<<i)-1))|(1<<i)
            if q and a>>q[0]&1 and a>>q[1]&1:p=1
            else:p=0
            eqs.append((m,((b>>i)^(a>>i)^p)&1))
        try:sol,null=gf2(i+1,eqs)
        except ValueError:continue
        found.append((q,sol,len(null)))
    assert len(found)==1 and found[0][2]==0,(i,len(found),found[:3])
    models.append(found[0])
def inv(y):
    a=0
    for i,(q,sol,_) in enumerate(models):
        m=a|(1<<i);p=1 if q and a>>q[0]&1 and a>>q[1]&1 else 0
        bit=((y>>i)&1)^p^(bin(sol&m).count('1')&1)
        a|=bit<<i
    return a
msg=b''.join(inv(t).to_bytes(3,'little') for t in x['target']).rstrip(b'\0').decode()
assert x['answer_sha256']==hashlib.sha256(msg.encode()).hexdigest()
y=data(12,1);C=y['costs'];n=len(C)
prev=[[u for u,v in y['edges']+[[b,a] for a,b in y['edges']] if v==i and u<i] for i in range(n)]
suf=[0]*(n+1)
for i in range(n-1,-1,-1):suf[i]=suf[i+1]+min(C[i])
best=[10**9,None];col=[0]*n
def bt(i,c):
    if c+suf[i]>=best[0]:return
    if i==n:best[:]=[c,col[:]];return
    for k in range(4):
        if all(col[u]!=k for u in prev[i]):col[i]=k;bt(i+1,c+C[i][k])
bt(0,0)
answer(12,[msg,f"{best[0]}|{''.join(map(str,best[1]))}"])
