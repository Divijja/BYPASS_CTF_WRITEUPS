import sys;sys.path.insert(0,'.')
from el import *;from fin import fin
import itertools,random,numpy as np
A,B=load(5);c=A['observations'][0]['json'];pg=A['observations'][1]['json'];TR=c['compound_traces']
ops=sorted({i[0] for t in TR for i in t['instructions']});print(ops,len(TR))
N=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def step(r,n,a,b):
    if n=='XOR':r[a]^=b
    elif n=='ADD':r[a]=(r[a]+b)&255
    elif n=='ROL':k=b%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP':r[a],r[b]=r[b],r[a]
    elif n=='MIX':r[a]=(r[a]+r[b])&255
    elif n=='MUL':r[a]=(r[a]*(b|1))&255
    elif n=='XORMIX':r[a]^=r[b]
def inv(r,n,a,b):
    if n=='XOR':r[a]^=b
    elif n=='ADD':r[a]=(r[a]-b)&255
    elif n=='ROL':k=b%8;r[a]=((r[a]>>k)|(r[a]<<(8-k)))&255
    elif n=='SWAP':r[a],r[b]=r[b],r[a]
    elif n=='MIX':r[a]=(r[a]-r[b])&255
    elif n=='MUL':r[a]=(r[a]*pow(b|1,-1,256))&255
    elif n=='XORMIX':r[a]^=r[b]
# operand constraints: reg-reg ops need b<20 and a!=b
TRs=sorted(TR,key=lambda t:len(t['instructions']))
TB=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in TRs]
sols=[]
for pm in itertools.permutations(N):
    m=dict(zip(ops,pm))
    if any(m[i[0]] in('SWAP','MIX','XORMIX') and (i[2]>=20 or i[1]==i[2]) for t in TR for i in t['instructions']):continue
    cand=[set(range(20)) for _ in range(20)];ok=True
    for b0,ins,ex in TB:
        r=b0[:]
        for o,a,b in ins:step(r,m[o],a,b)
        for j in range(20):
            cand[j]={k for k in cand[j] if r[k]==ex[j]}
            if not cand[j]:ok=False;break
        if not ok:break
    if ok:sols.append((m,cand));print(m,[sorted(x) for x in cand])
m,cand=sols[0];perm=[next(iter(x)) for x in cand];assert all(len(x)==1 for x in cand)
ex=bytes.fromhex(pg['exported_terminal']);r=[0]*20
for j,k in enumerate(perm):r[k]=ex[j]
for o,a,b in reversed(pg['instructions']):inv(r,m[o],a,b)
a1=bytes(r).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f'{o}:{m[o]}' for o in ops)
e=B['observations'][0]['json'];rr=B['observations'][1]['json'];T=e['trials'];random.seed(2)
X=np.array([t[0]+[1] for t in T],float);Y=np.array([t[1] for t in T],float)
while True:
    s=random.sample(range(len(T)),9)
    try:w=np.linalg.solve(X[s][:,1:],Y[s]-X[s][:,0])
    except np.linalg.LinAlgError:continue
    if abs(w-w.round()).max()<1e-6:
        w=np.r_[1,w.round()]
        if (X@w!=Y).sum()<=9:break
w=[int(v) for v in w];y=rr['samples'];n=len(y);a2=None
for k in range(n):
    h=list(rr['history_oldest_first'])
    for i in range(n):
        v=y[(i+k)%n]-w[9]-sum(w[j]*h[-j] for j in range(1,9))
        if not 32<=v<127:break
        h.append(v)
    else:
        mm=bytes(h[8:])
        if zlib.crc32(mm)==rr['message_crc32']:a2=mm.decode()+'|'+','.join(map(str,w))
print(a1,a2);fin(5,a1,a2)
