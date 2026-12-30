import numpy as np
exec(open('g.py').read().split('pil=')[0].replace('print(','(lambda *a:None)('))
F=np.array([697,770,852,941,1209,1336,1477,1633.])
def rs(sp):
    nn=int(len(m)*sp);return np.interp(np.arange(nn)/sp,np.arange(len(m)),m)
def run(y,a,N,L):
    idx=a+L*np.arange(N)[:,None]+np.arange(int(L*.08),int(L*.92))
    W=np.exp(-2j*np.pi*np.outer(np.arange(len(idx[0])),F)/8000)*np.hanning(len(idx[0]))[:,None]
    return np.abs(y[idx]@W)
ys={sp:rs(sp) for sp in np.arange(.970,.9821,.001)}
for si,(s,t) in enumerate(segs):
    best=None
    for sp,y in ys.items():
        S,T=int(s*sp),int(t*sp)
        for L in (480,600):
            for off in range(-60,301,10):
                N=(T-S-off+40)//L
                p=run(y,S+off,N,L)
                sc=(p[:,:4].max(1)+p[:,4:].max(1)).mean()/L
                if best is None or sc>best[0]:best=(sc,L,off,N,float(sp),p,S,T)
    sc,L,off,N,sp,p,S,T=best
    k=p[:,:4].argmax(1)*4+p[:,4:].argmax(1)
    print(si,L,off,N,round(sp,3),T-S,flush=True)
    print(''.join('123A456B789C*0#D'[v] for v in k))
