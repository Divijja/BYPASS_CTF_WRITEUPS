import numpy as np, collections
C=np.load('../c.npy')
stones=[C[72+24*j:96+24*j,56+24*i:80+24*i] for j in range(10) for i in range(10)]
def enc(d):
    cw=[0]*16; k=0
    for p in range(1,16):
        if p not in (1,2,4,8): cw[p]=(d>>k)&1; k+=1
    s=0
    for p in range(1,16):
        if cw[p]: s^=p
    for q in (1,2,4,8):
        if s&q: cw[q]=1
    return cw[1:]
book=[];d=0
while len(book)<9:
    if sum(enc(d))%2==0: book.append(d)
    d+=1
print(book[:12],book[-1])
CW=np.array([enc(d) for d in book])
def D(s,k):
    return np.rot90(s if k<4 else s.T,k%4)
def orient(s,k):
    t=D(s,k); cor=[int(t[1,1]),int(t[1,22]),int(t[22,22]),int(t[22,1])]
    perm=np.zeros(4,int)
    for o,c in zip(cor,(3,2,1,0)): perm[o]=c
    return perm[t]
def edges(t): return np.array([t[0,4:19],t[4:19,0],t[23,4:19],t[4:19,23]])  # N W S E
res=[]; hist=collections.Counter(); 
for n,s in enumerate(stones):
    bg=np.bincount(np.concatenate([s[2],s[21],s[:,2],s[:,21]]),minlength=4).argmax()
    ok=[]
    for k in range(8):
        t=orient(s,k)
        bits=edges(t)&1
        dist=(bits[:,None,:]!=CW[None,:,:]).sum(2)  # 4x181
        if (dist.min(1)<=2).all(): ok.append((k,dist,bool((edges(D(s,k))!=bg).astype(int).tolist()==bits.tolist())))
    hist[len(ok)]+=1
    res.append(ok)
    if n<8: print(n,[(k,d.min(1).tolist(),same) for k,d,same in ok])
print(hist)
def core(t):
    v=t[4:20,4:20].ravel().reshape(64,4)
    return bytes((v@np.array([64,16,4,1])).astype(np.uint8).tolist())
