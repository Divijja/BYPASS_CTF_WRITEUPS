from chain import *; from util import *
import zlib,collections,numpy as np
A,B=load(35)['cryptograms']
o=obs(A);c=o['calibration.json'];F=c['feature_pairs'];n=len(F)
perm=[]
for k in range(8):
    sc,j=max((sum(f['sensor_b'][k]==f['canonical'][j] for f in F),j) for j in range(8));assert sc>=n-3;perm.append(j)
q=c['quantum'];G=c['gain_calibration']
sols=[(g,b) for g in c['gain_options'] for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1) if sum((g*x['level']+b)//q*q!=x['reading'] for x in G)<=5]
assert len(sols)==1,sols;g,b=sols[0]
RA=o['instrument-a.json']['rows'];RB=o['instrument-b.json']['rows'];na=o['instrument-a.json']['bad_count'];nb=o['instrument-b.json']['bad_count']
XA=np.array([[1]+r['features'] for r in RA]);YA=np.array([r['reading'] for r in RA])
XB=[]
for r in RB:
    x=[0]*8
    for k in range(8): x[perm[k]]=r['features'][k]
    XB.append([1]+x)
XB=np.array(XB);YB=np.array([r['reading'] for r in RB]);rng=np.random.default_rng(0);seen=set()
while True:
    I=rng.choice(len(RA),9,replace=False)
    try: v=np.linalg.solve(XA[I],YA[I])
    except np.linalg.LinAlgError: continue
    w=np.rint(v).astype(int)
    if not np.allclose(v,w,atol=1e-6) or np.abs(w).max()>27 or tuple(w) in seen: continue
    seen.add(tuple(w))
    badA=XA@w!=YA;badB=(g*(XB@w)+b)//q*q!=YB
    print(badA.sum(),badB.sum())
    if badA.sum()==na and badB.sum()==nb: break
ids=sorted([r['id'] for r,f in zip(RA,badA) if f]+[r['id'] for r,f in zip(RB,badB) if f])
j=lambda v:','.join(map(str,v))
a1=f'{j(w)}|{j(perm)}|{g},{b}|{j(ids)}';print(a1[:100])
o=obs(B);cap=o['capture.json'];cal=o['codebook-calibration.json']
def enc(n):
    d=[(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1];w=[0]*8;w[3],w[5],w[6],w[7]=d
    for p in (1,2,4): w[p]=sum(w[i] for i in range(1,8) if i&p and i!=p)&1
    return w[1:]
perm=[];pol=[]
for k in range(7):
    sc,i,s=max((sum(enc(n)[i]^s==ob[k] for n,ob in cal['training']),i,s) for i in range(7) for s in (0,1));perm.append(i);pol.append(s);print(sc,end=' ')
assert sorted(perm)==list(range(7))
W=cap['word_count'];bits=cap['bits'];tag={t['tag']:t['actual_plane'] for t in cal['plane_tags']}
planes={}
for i,t in enumerate(cap['planes']): planes[tag[t]]=bits[i*W:(i+1)*W]
nib=[]
for t in range(W):
    w=[0]*7
    for k in range(7): w[perm[k]]=int(planes[k][t])^pol[k]
    best=min(range(16),key=lambda n:sum(a!=b_ for a,b_ in zip(enc(n),w)));nib.append(best)
by=bytes(nib[i]*16+nib[i+1] for i in range(0,W,2));print(zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'))
a2=f"{by[:-4].decode()}|{j(perm)}|{''.join(map(str,pol))}";print(a2[:90])
submit(35,[a1,a2])
