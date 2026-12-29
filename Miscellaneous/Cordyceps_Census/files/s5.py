import sys;sys.path.insert(0,'.')
from lib import *
import numpy as np
from ortools.sat.python import cp_model
P=load(5)
d=P[0][2]['inventory.json']; M=cp_model.CpModel(); I=d['items']
X=[M.NewBoolVar('') for _ in I]
M.Add(sum(x*i['mass'] for x,i in zip(X,I))==d['total_mass'])
M.Add(sum(x*i['flux'] for x,i in zip(X,I))==d['total_flux'])
cl=sorted({i['class'] for i in I})
for c,n in zip(cl,d['class_counts']): M.Add(sum(x for x,i in zip(X,I) if i['class']==c)==n)
S=cp_model.CpSolver(); S.parameters.num_workers=8; assert S.Solve(M) in(2,4)
a1=','.join(sorted(i['id'] for x,i in zip(X,I) if S.Value(x))); print(a1)
d=P[1][2]; r=d['receiver.json']; sig=np.frombuffer(d['capture.i16'],'<i2').astype(float)
cs=np.concatenate([[0],np.cumsum(sig)])
sync=np.array([1 if c=='1' else -1 for c in r['sync']]); nbits=16+r['payload_bytes']*14
cands=[]
for base in r['base_candidates']:
  for p in r['extra_period_candidates']:
    L=np.array([base+((k+1)%p==0) for k in range(31*nbits)]); E=np.concatenate([[0],np.cumsum(L)])
    for ci,code in enumerate(r['chip_candidates']):
        chips=np.array(code); 
        st=np.arange(513)[:,None]
        ok=st[:,0]+E[-1]<=len(sig)
        st=st[ok]
        n=31*16
        seg=cs[st+E[1:n+1]]-cs[st+E[:n]]
        w=(sync[:,None]*chips[None,:]).ravel()
        v=seg@w/E[n]
        for i in np.argsort(-np.abs(v))[:3]: cands.append((abs(v[i]),base,p,ci,int(st[i,0]),np.sign(v[i])))
cands.sort(reverse=True)
a2=None
for sc,base,p,ci,s,pol in cands[:200]:
    L=np.array([base+((k+1)%p==0) for k in range(31*nbits)]); E=np.concatenate([[0],np.cumsum(L)])
    seg=cs[s+E[1:]]-cs[s+E[:-1]]
    soft=(seg.reshape(nbits,31)@np.array(r['chip_candidates'][ci]))*pol
    bits=(soft>0).astype(int)[16:]
    W=len(bits)//7; out=[]
    for i in range(W):
        c=[int(bits[j*W+i]) for j in range(7)]
        syn=0
        for k in range(7):
            if c[k]: syn^=k+1
        if syn: c[syn-1]^=1
        out.append(c[2]*8+c[4]*4+c[5]*2+c[6])
    b=bytes(out[i]*16+out[i+1] for i in range(0,W,2))
    if zlib.crc32(b[:32])==struct.unpack('>I',b[32:])[0]: a2=b[:32].decode(); print(sc,base,p,ci,s,pol,a2); break
assert a2, [c[:5] for c in cands[:5]]
open('a5.txt','w').write(a1+'\n'+a2)
