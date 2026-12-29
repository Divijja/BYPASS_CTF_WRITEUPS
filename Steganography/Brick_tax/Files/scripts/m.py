exec(open('l.py').read())
S=[];
for n in range(100):
    pick=[]
    for k,dist,_ in res[n]:
        t=orient(stones[n],k)
        if np.bincount(np.concatenate([t[2],t[21],t[:,2],t[:,21]]),minlength=4).argmax()==0: pick.append((k,dist,core(t)))
    if len(pick)>1:
        print('multi',n,[(p[0],p[1].min(1).tolist(),p[2][:10].hex(),p[2][10:]) for p in pick])
        pick.sort(key=lambda p:p[1].min(1).sum())
    S.append(pick[0])
def core_(t): pass
Dist=np.array([s[1] for s in S])  # 100x4x181
cores=np.array([list(s[2]) for s in S],dtype=np.uint8)
np.savez('../s.npz',Dist=Dist,cores=cores)
c=(Dist<=2).sum(2); print(np.bincount(c.ravel()))
print('zero-capable',(Dist[:,:,0]<=2).sum(), 'dmin',np.bincount(Dist.min(2).ravel()))
for n in range(100):
    b=S[n][2]
    print(n, b[:10].hex(), bytes(b[10:]) if sum(32<=x<127 for x in b[10:])>48 else '')
