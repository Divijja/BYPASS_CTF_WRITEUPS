import ast,zlib
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def kernel(j):
    o={x['name']:x['json'] for x in j['observations']};c=o['impulse-calibration.json'];r=o['shuffled-ring.json']
    tr=L(c['trials']);A=np.array([t[0] for t in tr],float);y=np.array([t[1] for t in tr],float);f=int(c['faults'])
    M=np.column_stack([A[:,1:],np.ones(len(y))]);z=y-A[:,0]
    rng=np.random.default_rng(1);sol=None
    while sol is None:
        idx=np.array([rng.choice(len(y),9,replace=False) for _ in range(5000)])
        a=M[idx];ok=abs(np.linalg.det(a))>.5
        s=np.linalg.solve(a[ok],z[idx][ok][...,None])[...,0];rr=np.round(s)
        for v in rr[np.abs(s-rr).max(1)<1e-6]:
            if (np.abs(M@v-z)>.5).sum()==f: sol=[int(q) for q in v];break
    h=[1]+sol[:8];b=sol[8]
    hist=L(r['history_oldest_first']);S=L(r['samples']);crc=int(r['message_crc32']);found=[]
    for rot in range(len(S)):
        for seq in (S[rot:]+S[:rot],):
            x=hist[:]
            for v in seq:
                q=v-b-sum(h[k]*x[-k] for k in range(1,9))
                if not 0<=q<128: break
                x.append(q)
            else:
                s=''.join(map(chr,x[8:]))
                if zlib.crc32(s.encode())==crc: found.append(s)
    assert len(found)==1
    return found[0]+'|'+','.join(map(str,h+[b]))
def lines(n,runs,total):
    k=len(runs);known=sum(r for r in runs if r);nulls=sum(r is None for r in runs)
    res=[]
    def rec(i,pos,mask,used,nl):
        if i==k:
            if used==total: res.append(mask)
            return
        r=runs[i]
        rest=sum(x if x else 1 for x in runs[i+1:])+(k-i-1)
        opts=[r] if r else range(1,total-known-(nulls-1)+1)
        for ln in opts:
            if r is None and nl==1 and used+ln+sum(x for x in runs[i+1:] if x)!=total: continue
            for s in range(pos,n-ln-rest+1):
                rec(i+1,s+ln+1,mask|(((1<<ln)-1)<<s),used+ln,nl-(r is None))
    rec(0,0,0,0,nulls)
    return res
def nono(j):
    d=j['observations'][0]['json'];n=int(d['size']);R=L(d['rows']);C=L(d['columns'])
    cand=[]
    for ln in R+C:
        m=np.array(lines(n,ln['runs'],ln['total']),np.int64)
        cand.append(((m[:,None]>>np.arange(n))&1).astype(np.int8))
    idx=np.arange(n*n).reshape(n,n)
    lidx=[idx[i] for i in range(n)]+[idx[:,i] for i in range(n)]
    h=n//2
    groups=[(idx[:h,:h].ravel(),d['quadrants']),]
    q=L(d['quadrants']);dg=L(d['diagonals'])
    groups=[(idx[:h,:h].ravel(),q[0]),(idx[:h,h:].ravel(),q[1]),(idx[h:,:h].ravel(),q[2]),(idx[h:,h:].ravel(),q[3]),
            (np.array([idx[i,i] for i in range(n)]),dg[0]),(np.array([idx[i,n-1-i] for i in range(n)]),dg[1])]
    def prop(g,cand):
        while True:
            ch=False
            for li,c in enumerate(cand):
                cells=lidx[li];k=g[cells];m=k>=0
                if m.any():
                    keep=(c[:,m]==k[m]).all(1)
                    if not keep.all(): c=c[keep];cand[li]=c
                if not len(c): return False
                lo=c.min(0);hi=c.max(0)
                new=(lo==hi)&~m
                if new.any(): g[cells[new]]=lo[new];ch=True
            for cells,t in groups:
                k=g[cells];ones=(k==1).sum();unk=(k<0).sum()
                if ones>t or ones+unk<t: return False
                if unk and (ones==t or ones+unk==t):
                    g[cells[k<0]]=0 if ones==t else 1;ch=True
            if not ch: return True
    sols=[]
    def search(g,cand):
        if len(sols)>1 or not prop(g,cand): return
        if (g>=0).all(): sols.append(g.copy());return
        li=min((i for i in range(2*n) if len(cand[i])>1),key=lambda i:len(cand[i]))
        cells=lidx[li];p=cand[li].mean(0);u=np.nonzero(g[cells]<0)[0]
        pos=u[np.argmin(abs(p[u]-.5))]
        for v in (1,0):
            g2=g.copy();g2[cells[pos]]=v;search(g2,list(cand))
    search(np.full(n*n,-1),cand)
    assert len(sols)==1,len(sols)
    return ''.join(map(str,sols[0]))
SOLVERS={'Resonance Kernel':kernel,'Ivory Mosaic: Missing Runs':nono}
