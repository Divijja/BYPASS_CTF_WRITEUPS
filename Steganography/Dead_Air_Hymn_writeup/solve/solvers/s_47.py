import ast,random,zlib,base64,collections
import numpy as np
from gf import bw,pev
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def ghost(j):
    o={x['name']:x['json'] for x in j['observations']};c=o['calibration.json'];fp=L(c['feature_pairs'])
    perm=[]
    for k in range(8):
        n,i=max((sum(r['sensor_b'][k]==r['canonical'][i] for r in fp),i) for i in range(8));assert n>=len(fp)-int(c['feature_pair_faults']);perm.append(i)
    assert len(set(perm))==8
    Q=int(c['quantum']);gc=L(c['gain_calibration']);gs=[]
    bl,bh=L(c['bias_bounds'])
    for g in L(c['gain_options']):
        for b in range(bl,bh+1):
            if sum((g*r['level']+b)//Q*Q!=r['reading'] for r in gc)==int(c['gain_faults']): gs.append((g,b))
    assert len(gs)==1,gs;g,b=gs[0]
    A=L(o['instrument-a.json']['rows']);B=L(o['instrument-b.json']['rows'])
    na=int(o['instrument-a.json']['bad_count']);nb=int(o['instrument-b.json']['bad_count'])
    XA=np.array([[1]+r['features'] for r in A],float);yA=np.array([r['reading'] for r in A],float)
    XB=[]
    for r in B:
        x=[0]*8
        for k in range(8): x[perm[k]]=r['features'][k]
        XB.append([1]+x)
    XB=np.array(XB,float);yB=np.array([r['reading'] for r in B],float)
    rng=np.random.default_rng(1)
    for it in range(2000):
        idx=np.array([rng.choice(len(A),9,replace=False) for _ in range(2000)])
        M=XA[idx];ok=abs(np.linalg.det(M))>.5
        s=np.linalg.solve(M[ok],yA[idx][ok][...,None])[...,0];r=np.round(s)
        for co in r[(np.abs(s-r).max(1)<1e-6)&(np.abs(r).max(1)<=27)]:
            ba=XA@co!=yA
            if ba.sum()!=na: continue
            bbad=np.floor((g*(XB@co)+b)/Q)*Q!=yB
            if bbad.sum()!=nb: continue
            ids=sorted([A[i]['id'] for i in np.nonzero(ba)[0]]+[B[i]['id'] for i in np.nonzero(bbad)[0]])
            cs=lambda v:','.join(str(int(x)) for x in v)
            return f"{cs(co)}|{cs(perm)}|{g},{b}|{','.join(ids)}"
    raise Exception('fail')
def morgue(j):
    d=j['observations'][0]['json'];p=int(d['field']);k=int(d['degree'])+1;e=int(d['corrupt_per_group']);cols=int(d['value_columns']);t=int(d['classification_tag_bytes'])
    G=collections.defaultdict(list)
    for o in j['observations'][1:]:
        b=base64.b64decode(o['base64']);G[b[:t]].append((o['name'].split('/')[-1][:-4],b[t],[int.from_bytes(b[t+1+2*i:t+3+2*i],'big') for i in range(cols)]))
    chunks={};bad=set()
    for tag,v in G.items():
        rows=[[0]*cols for _ in range(k)]
        for c in range(cols):
            f=bw([(x,val[c]) for _,x,val in v],k,e,p);assert f
            for i in range(k): rows[i][c]=f[i]
            for sid,x,val in v:
                if pev(f,x,p)!=val[c]: bad.add(sid)
        by=bytes(x for r in rows for x in r);i,n=by[0],by[1]
        assert zlib.crc32(by[:2+n])==int.from_bytes(by[2+n:6+n],'big');chunks[i]=by[2:2+n].decode()
    assert sorted(chunks)==list(range(len(chunks))) and len(bad)==e*len(G)
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad))
SOLVERS={'Ghost Instrument: Coupled Sensors':ghost,'Stripe Morgue':morgue}
