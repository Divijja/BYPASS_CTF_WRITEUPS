import ast,random,itertools
import numpy as np
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def rec(j):
    d=j['observations'][0]['json'];p=int(d['modulus']);n=int(d['order']);tr=L(d['traces']);rng=random.Random(1)
    def run(seed,c,cnt):
        s=list(seed)
        for _ in range(cnt): s.append(sum(a*b for a,b in zip(c,s[::-1][:n]))%p)
        return s
    while True:
        q=rng.sample(tr,n)
        c=solve_mod([t[:n][::-1] for t in q],[t[n] for t in q],p)
        if c is None: continue
        if all(sum(a!=b for a,b in zip(run(t[:n],c,len(t)-n),t))==1 for t in tr): break
    f=run(L(d['terminal_seed']),c,int(d['forecast_count']))[n:]
    return ','.join(map(str,c))+'|'+','.join(map(str,f))
def sky(j):
    o={x['name']:x['json'] for x in j['observations']};st=L(o['catalog.json']['stars']);d=o['plate.json']
    ids=[s[0] for s in st];C=np.array([complex(s[1],s[2]) for s in st]);idx={k:i for i,k in enumerate(ids)}
    det=np.array([complex(*p) for p in L(d['detected_stars'])]);fid=np.array([complex(*p) for p in L(d['fiducials'])])
    cand=[idx[k] for k in L(d['possible_fiducial_ids'])];lo,hi=L(d['scale_bounds']);tol=float(d['matching_tolerance']);need=int(d['genuine_stars'])
    CC=C[cand];sols=set()
    for refl in (False,True):
        Z=C.conj() if refl else C;Zc=Z[cand]
        for f1,f2 in [(0,1)]:
            for a in range(len(cand)):
                for b in range(len(cand)):
                    if a==b: continue
                    m=(fid[f2]-fid[f1])/(Zc[b]-Zc[a])
                    if not lo*.97<=abs(m)<=hi*1.03: continue
                    t=fid[f1]-m*Zc[a]
                    P=m*Zc+t
                    dist=np.abs(P[None,:]-fid[:,None])
                    if (dist.min(1)>15).any(): continue
                    sel=list(dist.argmin(1))
                    if len(set(sel))<5: continue
                    pz=Z[[cand[s] for s in sel]];pd=fid
                    for it in range(8):
                        A=np.column_stack([pz,np.ones(len(pz))]);mm,tt=np.linalg.lstsq(A,pd,rcond=None)[0]
                        D=np.abs((mm*Z+tt)[None,:]-det[:,None]);best=D.argmin(1);ok=D[np.arange(len(det)),best]<=tol
                        pz=np.concatenate([Z[[cand[s] for s in sel]],Z[best[ok]]]);pd=np.concatenate([fid,det[ok]])
                    stars={ids[i] for i in best[ok]}-{ids[cand[s]] for s in sel}
                    if len(stars)>=need-3 and lo<=abs(mm)<=hi:
                        sols.add((len(stars),tuple(sorted(stars)),tuple(sorted(ids[cand[s]] for s in sel))))
    good=[s for s in sols if s[0]==need]
    assert len(good)==1,[(s[0],s[2]) for s in sols]
    return ','.join(good[0][1])+'|'+','.join(good[0][2])
SOLVERS={'Frozen Recurrence':rec,'Cold Constellation: Twin Plates':sky}
