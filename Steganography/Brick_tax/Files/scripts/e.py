import numpy as np
z=np.load('../g.npz'); P=z['p']%4; Q=z['q']%4; N=353
rng=np.random.default_rng(1)
X=rng.integers(0,N,6000); Y=rng.integers(0,N,6000)
pa,pb=(5,68),(347,68); qa,qb=(73,301),(279,199)
res=[]
for name,(s0,s1,d0,d1,S,D) in {'p2q':(pa,pb,qa,qb,P,Q),'p2qswap':(pa,pb,qb,qa,P,Q)}.items():
    dx=(s1[0]-s0[0])%N; dy=(s1[1]-s0[1])%N; inv=pow(dx,-1,N)
    Dx=(d1[0]-d0[0])%N; Dy=(d1[1]-d0[1])%N
    ux=X-s0[0]; uy=Y-s0[1]; key=S[Y,X]*4
    t=ux*inv%N   # dy==0 so first column follows from Dx,Dy
    for b in range(N):
        d=np.arange(N)[:,None]
        nx=(Dx*inv*ux+b*uy+d0[0])%N
        nx=np.broadcast_to(nx,(N,len(X)))
        ny=(Dy*inv*ux+d*uy+d0[1])%N
        v=key+D[ny,nx]+16*d
        h=np.bincount(v.ravel(),minlength=16*N).reshape(N,16)
        chi=((h-len(X)/16)**2).sum(1)/(len(X)/16)
        i=int(chi.argmax()); res.append((float(chi[i]),name,b,i))
    top=sorted([r for r in res if r[1]==name],reverse=True)[:5]
    print(name,top,flush=True)
