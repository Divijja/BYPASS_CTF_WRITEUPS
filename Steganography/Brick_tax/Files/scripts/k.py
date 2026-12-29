import numpy as np, collections
C=np.load('../c.npy')
stones=[C[72+24*j:96+24*j,56+24*i:80+24*i] for j in range(10) for i in range(10)]
E=[]
for s in stones:
    bg=np.bincount(np.concatenate([s[2],s[21],s[:,2],s[:,21]]),minlength=4).argmax()
    for e in (s[0,4:20],s[4:20,0],s[23,4:20],s[4:20,23]):
        E.append([int(v!=bg) for v in e])
E=np.array(E)
def x(bits,pos):
    r=np.zeros(len(bits),int)
    for i,p in enumerate(pos): r^=bits[:,i]*p
    return r
for rev in (0,1):
    B=E[:,::-1] if rev else E
    std=list(range(1,16))
    sysp=[3,5,6,7,9,10,11,12,13,14,15,1,2,4,8]
    for name,pos in (('std',std),('sys',sysp)):
        for off,nm in ((0,'plast'),(1,'pfirst')):
            body=B[:,off:off+15]
            s=x(body,pos); par=B.sum(1)%2
            print(rev,name,nm,((s==0)&(par==0)).sum(),(s==0).sum(), end='; ')
        print()
print('parity even',(E.sum(1)%2==0).sum(),'zero',(E.sum(1)==0).sum())
print(collections.Counter(E.sum(1).tolist()))
