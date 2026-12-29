import numpy as np, collections
C=np.load('../c.npy')
stones=[C[72+24*j:96+24*j,56+24*i:80+24*i] for j in range(10) for i in range(10)]
def D(s,k): 
    s=s if k<4 else s.T
    return np.rot90(s,k%4)
def orient(s,k):
    t=D(s,k)
    cor=[int(t[1,1]),int(t[1,22]),int(t[22,22]),int(t[22,1])]
    if len(set(cor))!=4: return None
    perm=np.zeros(4,int)
    for o,c in zip(cor,(3,2,1,0)): perm[o]=c
    return perm[t]
def edges(t): return [t[0,4:19],t[4:19,0],t[23,4:19],t[4:19,23]]  # N W S E
def syn(bits):
    x=0
    for i,b in enumerate(bits):
        if b: x^=i+1
    return x
cnt=collections.Counter()
for n,s in enumerate(stones):
    ring=np.concatenate([s[2],s[21],s[:,2],s[:,21]])
    bg=np.bincount(ring,minlength=4).argmax()
    cands=[]
    for k in range(8):
        t=orient(s,k)
        if t is None: cnt['badcorner']+=1; continue
        if D(s,k)[22,1]!=bg: continue
        E=[e&1 for e in edges(t)]
        cands.append((sum(syn(e)!=0 for e in E),k,[syn(e) for e in E],[''.join(map(str,e)) for e in E], sorted(set(int(v) for e in edges(t) for v in e))))
    cands.sort()
    if n<6:
        for c in cands: print(n,c)
    cnt[tuple(c[0] for c in cands)]+=1
print(cnt)

acc=np.zeros((24,24),int)
for s in stones:
    ring=np.concatenate([s[2],s[21],s[:,2],s[:,21]]); bg=np.bincount(ring,minlength=4).argmax()
    acc+=(s!=bg)
np.set_printoptions(linewidth=200)
print('row0',acc[0]); print('row1',acc[1]); print('row2',acc[2]); print('row3',acc[3]);print('col0',acc[:,0]); print('row23',acc[23]); print('col23',acc[:,23])
