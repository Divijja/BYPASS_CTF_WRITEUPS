from lib import *
import itertools,numpy as np
G=files(3);O=G[0][1]['observations.json'];F=65535;print(O.keys())
N=['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR']
rol=lambda x,n:((x<<(n&15))|(x>>(16-(n&15))))&F
def st(r,o,a,b):
    if o=='XOR':r[a]^=b
    elif o=='ADD':r[a]=r[a]+b&F
    elif o=='ROT':r[a]=rol(r[a],b)
    elif o=='SWAP':r[a],r[b]=r[b],r[a]
    elif o=='MIX':r[a]=r[a]+r[b]&F
    elif o=='MUL':r[a]=r[a]*(2*b+1)&F
    else:r[a]^=r[b]&0xfff0
def inv(r,o,a,b):
    if o=='ADD':r[a]=r[a]-b&F
    elif o=='ROT':r[a]=rol(r[a],-b&15)
    elif o=='MIX':r[a]=r[a]-r[b]&F
    elif o=='MUL':r[a]=r[a]*pow(2*b+1,-1,65536)&F
    else:st(r,o,a,b)
prog=[k for k in O if k not in('probes','terminal','answer_sha256')];print(prog)
cs=sorted({i[0] for t in O['probes'] for i in t[1]})
def ok(M):
    for b,I,e in O['probes']:
        r=list(b)
        try:
            for o,x,y in I:st(r,M[o],x,y)
        except IndexError:return 0
        if r!=e:return 0
    return 1
a1=None
for p in itertools.permutations(N):
    M=dict(zip(cs,p))
    if ok(M):
        r=list(O['terminal'])
        for o,a,b in reversed(O[prog[0]]):inv(r,M[o],a,b)
        s=','.join(map(str,r));k=hashlib.sha256(s.encode()).hexdigest()==O['answer_sha256'];print(M,s,k)
        if k:a1=s
B=G[1][1]['binary-calibration.json'];rows=[]
for j in range(20):
    f=np.zeros(1<<20,np.int32)
    for x,y in B['traces']:f[x]+=1-2*(y>>j&1)
    for i in range(20):
        f=f.reshape(-1,2,1<<i);f=np.stack([f[:,0]+f[:,1],f[:,0]-f[:,1]],1)
    f=f.reshape(-1);g=np.abs(f);m=int(g.argmax());h=np.partition(g,-2)[-2:]
    rows.append((m,int(f[m]<0)));print(j,(len(B['traces'])-h)//2,end=' ')
def solve(y):
    A=[(m,(y>>j&1)^c) for j,(m,c) in enumerate(rows)];
    for c in range(20):
        p=next(i for i in range(c,20) if A[i][0]>>c&1);A[c],A[p]=A[p],A[c]
        for i in range(20):
            if i!=c and A[i][0]>>c&1:A[i]=(A[i][0]^A[c][0],A[i][1]^A[c][1])
    return sum(b<<i for i,(_,b) in enumerate(A))
a2=','.join('%05x'%solve(y) for y in B['capture'])
nxt(3,[a1,a2])
