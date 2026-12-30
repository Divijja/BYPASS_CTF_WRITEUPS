import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(37);e=A['observations'][0]['json'];bs=e['bases'];n=len(bs)
def dig(x):
    o=[]
    for b in bs:o.append(x%b);x//=b
    return o
cand=[set(range(n)) for _ in range(n)]
for v,ex in e['probes']:
    d=dig(v)
    for j in range(n):cand[j]={k for k in cand[j] if d[k]==ex[j]}
print([sorted(c) for c in cand])
# assignment
for pm in itertools.product(*[sorted(c) for c in cand]):
    if len(set(pm))==n:
        d=[0]*n
        for j,k in enumerate(pm):d[k]=e['target'][j]
        x=0
        for k in reversed(range(n)):x=x*bs[k]+d[k]
        if hashlib.sha256(str(x).encode()).hexdigest()==e['answer_sha256']:a1=str(x);break
e=B['observations'][0]['json'];W=e['weights'];N=len(W);h=N//2
def side(idx):
    D=defaultdict(list)
    for m in range(1<<len(idx)):
        s=c=0;k=0
        for t,i in enumerate(idx):
            if m>>t&1:s+=W[i];c+=(i+1)**3;k+=1
        D[(k,s,c)].append(m)
    return D
L=side(range(h));Rr=side(range(h,N));sol=[]
for (k,s,c),ms in L.items():
    key=(15-k,e['sum']-s,e['check']-c)
    for m2 in Rr.get(key,[]):
        for m in ms:sol.append(sorted([i for i in range(h) if m>>i&1]+[h+i for i in range(N-h) if m2>>i&1]))
for s in sol:
    a2=','.join(map(str,s))
    if hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256']:break
print(a1,a2);fin(37,a1,a2)
