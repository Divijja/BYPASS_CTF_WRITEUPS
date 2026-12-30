exec(open('k.py').read().split('ys={')[0])
m=(x[:,0]-x[:,1])/2; y=rs(.976)
KEYS='123A456B789C*0#D'
def basis(L):
    n=np.arange(L);B=[]
    for r in range(4):
        for c in range(4):
            A=np.stack([f(2*np.pi*F[i]*n/8000) for i in (r,4+c) for f in (np.cos,np.sin)],1)
            B.append(np.linalg.qr(A)[0])
    return np.array(B)
Bs={L:basis(L) for L in (480,600)}
cum=np.concatenate([[0],np.cumsum(y**2)])
def cost(a,L):
    pr=((np.swapaxes(Bs[L],1,2)@y[a:a+L])**2).sum(1)
    k=int(pr.argmax());return cum[a+L]-cum[a]-pr[k],k
def quiet(a,c):
    pass
for si,(s,t) in enumerate(segs):
    S,T=int(s*.976),int(t*.976)
    st=12;A=S-48;Z=T+48
    grid=range(A,Z+1,st);best={}
    # quiet lead-in / tail are free starts and ends
    for p in grid:
        if p<=S+360: best[p]=(cum[p]-cum[A],None,None)
        for L in (480,600):
            q=p-L
            if q in best:
                c,k=cost(q,L);v=best[q][0]+c
                if p not in best or v<best[p][0]:best[p]=(v,q,(k,L))
    ends=[p for p in best if p>=T-360 and p<len(y)]
    e=min(ends,key=lambda p:best[p][0]+cum[min(Z,len(y))]-cum[p])
    out=[];p=e
    while best[p][1] is not None:
        out.append(best[p][2]);first=best[p][1];p=first
    out=out[::-1]
    txt=''.join(KEYS[k] for k,L in out);bits=''.join('1' if L==600 else '0' for k,L in out)
    print(si,len(out),p-S,T-e,'res',round(best[e][0]/(cum[Z]-cum[A]),3));print(txt);print(bits,flush=True)
