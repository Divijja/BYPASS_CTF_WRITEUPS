from lib import *
import random,numpy as np
G=files(19);O=G[0][1]['network.json'];print({k:len(v) if hasattr(v,'__len__') else v for k,v in O.items()});n=25
perm=[Counter(c.index(e[s]) for c,e in O['label_calibration'] if e[s] in c).most_common(1)[0][0] for s in range(n)]
print(sorted(perm)==list(range(n)))
pk=next(k for k in O if isinstance(O[k],list) and isinstance(O[k][0],dict));X=np.array([q['probe'] for q in O[pk]],float);Y=np.array([q['measured'] for q in O[pk]],float)
A=np.zeros((n,n),int);rng=np.random.default_rng(1)
for s in range(n):
    b=perm[s]
    while 1:
        i=rng.permutation(len(X))[:n]
        try:v=np.linalg.solve(X[i],Y[i,s])
        except Exception:continue
        w=np.rint(v)
        if np.abs(v-w).max()>1e-3 or w.min()<0 or w.max()>1:continue
        if (X@w!=Y[:,s]).sum()<=O['max_corrupt_per_channel']:break
    A[b]=w.astype(int)
print((A==A.T).all(),A.trace());N=O['nodes']
a1=','.join(f'{N[i]}>{N[j]}' for i in range(n) for j in range(i+1,n) if A[i,j])+'|'+','.join(map(str,perm))
O=G[1][1]['compound-traces.json'];Q=G[1][1]['recording.json'];S=O['states'];I=O['input_symbols']
T=[(S.index(t['start']),[I.index(c) for c in t['inputs']],t['outputs'],S.index(t['end'])) for t in O['traces']]
o=np.full((len(S),4),-1)
for s,i,e,_ in T:assert o[s,i[0]] in(-1,e[0]);o[s,i[0]]=e[0]
print('missing',(o<0).sum(),len(T))
def cost(nx,L):
    c=0
    for s,i,e,f in L:
        for k,(x,y) in enumerate(zip(i,e)):
            if o[s,x]!=y:c+=1 if k==1 else 5
            s=nx[s][x]
        c+=5*(s!=f)
    return c
nx=[[0]*4 for _ in S]
for s in range(len(S)):
    for x in range(4):
        L=[t for t in T if t[0]==s and t[1][0]==x]
        nx[s][x]=max(range(len(S)),key=lambda t:sum(o[t,q[1][1]]==q[2][1] for q in L if len(q[1])>1)+sum(3*(q[3]==t) for q in L if len(q[1])==1))
c=cost(nx,T);print(c)
ch=True
while ch:
    ch=False
    for s in range(len(S)):
        for x in range(4):
            for t in range(len(S)):
                old=nx[s][x]
                if t==old:continue
                nx[s][x]=t;d=cost(nx,T)
                if d<c:c=d;ch=True
                else:nx[s][x]=old
    print(c)
s=S.index(Q['initial']);m=''
for y in Q['encoded']:
    x=list(o[s]).index(y);m+=I[x];s=nx[s][x]
print(m,S[s]==Q['terminal'],zlib.crc32(m.encode())==Q['crc32'])
def tb(f):return hashlib.sha256('\n'.join(f'{f(s)},{I[x]},{o[s,x]},{f(nx[s][x])}' for s in range(len(S)) for x in range(4)).encode()).hexdigest()
nxtalt(19,[[a1],[m+'|'+tb(lambda s:S[s]),m+'|'+tb(str)]])
