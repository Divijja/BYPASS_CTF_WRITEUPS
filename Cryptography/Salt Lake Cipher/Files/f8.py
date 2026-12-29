from ac import *; from gf2 import *; import zlib,struct
C=folio(8)['cryptograms']
d=C[1]['observations'][0]['json'];n=32
X=[a for a,b in d['probes']]
M=[];K=[]
for i in range(n):
    v,bad=affine_fit(X,[(b>>i)&1 for a,b in d['probes']],n,17)
    M.append(v&(2**n-1));K.append(v>>n)
out=b''.join(struct.pack('<I',invert(M,K,y,n)) for y in d['target'])
print(out); check(8,1,out.rstrip(b'\0').decode())
o=C[0]['observations'];ex=o[0]['json']['examples'];li=o[1]['json'];syms=o[0]['json']['symbols']
lo,hi=o[0]['json']['minimum_lexeme_length'],o[0]['json']['maximum_lexeme_length']
def splits(g,enc,D):
    if not g:
        if not enc: yield D
        return
    s=g[0]
    if s in D:
        if enc.startswith(D[s]): yield from splits(g[1:],enc[len(D[s]):],D)
        return
    for L in range(lo,hi+1):
        if L>len(enc): break
        w=enc[:L]
        if any(w.startswith(v) or v.startswith(w) for v in D.values()): continue
        E=dict(D);E[s]=w
        yield from splits(g[1:],enc[L:],E)
sols=[]
def bt(D,rem):
    if len(sols)>3: return
    if not rem: sols.append(D);return
    best=None
    for e in rem:
        c=[]
        for E in splits(e['gloss'],e['encoded'],D):
            c.append(E)
            if best and len(c)>=len(best[1]): break
        if best is None or len(c)<len(best[1]):
            best=(e,c)
            if len(c)<=1: break
    e,c=best
    for E in c: bt(E,[x for x in rem if x is not e])
import sys;sys.setrecursionlimit(10000)
bt({},ex);print('sols',len(sols),len(syms))
for D in sols:
    inv={v:k for k,v in D.items()};s=li['encoded'];o_='';i=0
    while i<len(s):
        for L in range(lo,hi+1):
            if s[i:i+L] in inv: o_+=inv[s[i:i+L]];i+=L;break
        else: break
    if len(o_)==li['symbol_count'] and zlib.crc32(o_.encode())==li['crc32']:
        check(8,0,o_+'|'+','.join(D[s] for s in syms));break
