from lib import *
import functools
c=load(14);d=ob(c[0]);T=d['terminals']
@functools.lru_cache(None)
def best(S,i,j):
    if j-i==1:return (d['leaf_costs'][S][T[i]],f'{S}({T[i]})')
    r=(10**9,'')
    for p,l,rt,co in d['rules']:
        if p!=S:continue
        for k in range(i+1,j):
            a=best(l,i,k);b=best(rt,k,j);t=a[0]+b[0]+co
            if t<=r[0]:r=min(r,(t,f'{S}({a[1]},{b[1]})'))
    return r
co,tr=best(d['root'],0,len(T));a=f'{co}|{tr}'
g=ob(c[1]);print([k for k in g])
key=[k for k in g if k not in('width','known','checksum')][0]
ob_=g[key];print(ob_[:2])
rows=[]
for o in ob_:
    cells=o['cells'] if isinstance(o,dict) else o[0];val=(o.get('parity',o.get('value')) if isinstance(o,dict) else o[1])
    v=0
    for q in cells:v^=1<<q
    rows.append((v,val))
rows+=[(1<<int(k),v) for k,v in g['known'].items()]
piv={}
for v,r in rows:
    for p,(pv,pr) in piv.items():
        if v>>p&1:v^=pv;r^=pr
    if not v:assert not r;continue
    p=v.bit_length()-1
    for q in piv:
        if piv[q][0]>>p&1:piv[q]=(piv[q][0]^v,piv[q][1]^r)
    piv[p]=(v,r)
assert len(piv)==169
b=''.join(str(piv[i][1]) for i in range(169));print(a,b,zlib.crc32(b.encode())==g['checksum'])
nxt(14,a,b)
