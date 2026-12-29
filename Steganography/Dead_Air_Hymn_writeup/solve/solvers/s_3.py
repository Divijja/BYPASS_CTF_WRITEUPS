import base64
from gf import *
def serial(j):
    d=j['observations'][0]['json'];p=d['p'];pr={}
    for l,a,b in d['probes']: pr.setdefault(l,[]).append((a,b))
    f={}
    for l,v in pr.items():
        (x1,y1),(x2,y2)=v[:2];a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p
        assert all((a*x+b)%p==y for x,y in v);f[l]=(a,b)
    z=d['terminal']
    for c in reversed(d['program']):
        a,b=f[c];z=(z-b)*pow(a,-1,p)%p
    return str(z)
def ppm(b):
    import numpy as np
    assert b[:2]==b'P6'
    i=2;tok=[]
    while len(tok)<3:
        while b[i:i+1].isspace(): i+=1
        if b[i:i+1]==b'#':
            while b[i]!=10:i+=1
            continue
        k=i
        while not b[i:i+1].isspace(): i+=1
        tok.append(int(b[k:i]))
    w,h,_=tok
    return np.frombuffer(b[i+1:i+1+w*h*3],np.uint8).reshape(h,w,3).astype(int)
def mosaic(j):
    import numpy as np,sys
    sys.setrecursionlimit(10000)
    obs=j['observations'];card=obs[0]['json'];n=int(card['size']);th=int(card['threshold'])
    tiles={o['name'].split('/')[-1][:-4]:ppm(base64.b64decode(o['base64'])) for o in obs if o['name'].endswith('.ppm')}
    ids=sorted(tiles);N=len(ids)
    E=np.zeros((N,4,4,22,3),int)
    for t,i in enumerate(ids):
        for k in range(4):
            a=np.rot90(tiles[i],-k)
            E[t,k]=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
    ext=(E<=6).all((3,4))
    F=E.reshape(N*4,4,66);X=ext.reshape(N*4,4)
    comp={}
    for s in range(4):
        o=(s+2)%4
        dist=np.abs(F[:,None,s]-F[None,:,o].reshape(1,N*4,22,3)[:,:,::-1].reshape(1,N*4,66)).sum(2)
        M=(dist<=th)&~X[:,None,s]&~X[None,:,o]
        for a in range(N*4):
            for b in range(a//4*4,a//4*4+4): M[a,b]=False
        comp[s]=M
    D=[(0,-1),(1,0),(0,1),(-1,0)]
    dom={}
    for r in range(n):
        for c in range(n):
            want=np.array([r==0,c==n-1,r==n-1,c==0])
            dom[(c,r)]=(X==want).all(1)
    a=ids.index(card['anchor'])
    for cell in dom:
        if cell==(0,0): dom[cell]=dom[cell]&(np.arange(N*4)//4==a)
        else: dom[cell]=dom[cell]&(np.arange(N*4)//4!=a)
    sols=[]
    def prop(dom,queue):
        while queue:
            c=queue.pop()
            v=dom[c];cnt=v.sum()
            if cnt==0: return False
            ts=np.unique(np.nonzero(v)[0]//4)
            for s,(dx,dy) in enumerate(D):
                nb=(c[0]+dx,c[1]+dy)
                if nb in dom:
                    nv=dom[nb]&comp[s][v].any(0)
                    if nv.sum()<dom[nb].sum():
                        dom[nb]=nv;queue.add(nb)
            if len(ts)==1:
                t=ts[0]
                for o in dom:
                    if o!=c and dom[o][t*4:t*4+4].any():
                        nv=dom[o].copy();nv[t*4:t*4+4]=False;dom[o]=nv;queue.add(o)
        allv=np.zeros(N*4,bool)
        for v in dom.values(): allv|=v
        return allv.reshape(N,4).any(1).all()
    def search(dom):
        if len(sols)>1: return
        open_=[(v.sum(),c) for c,v in dom.items() if v.sum()>1]
        if not open_: sols.append({c:int(np.nonzero(v)[0][0]) for c,v in dom.items()});return
        _,c=min(open_)
        for val in np.nonzero(dom[c])[0]:
            d=dict(dom);v=np.zeros(N*4,bool);v[val]=True;d[c]=v
            if prop(d,{c}): search(d)
    if prop(dom,set(dom)): search(dom)
    assert len(sols)==1,len(sols)
    s=sols[0]
    return ','.join(f'{ids[s[(c,r)]//4]}:{s[(c,r)]%4}' for r in range(n) for c in range(n))
SOLVERS={'Serial Operators':serial,'Mosaic of Salt: Damaged Tesserae':mosaic}
