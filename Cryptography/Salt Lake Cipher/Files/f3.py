from ac import *; from lib import *; import zlib
C=folio(3)['cryptograms']
d=C[0]['observations'][0]['json'];n=d['width']**2
rows=[[int(i in q['cells']) for i in range(n)]+[q['parity']] for q in d['parities']]
rows+=[[int(i==int(k)) for i in range(n)]+[v] for k,v in d['known'].items()]
v=solve([r[:n] for r in rows],[r[n] for r in rows],2);assert len(null([r[:n] for r in rows],n,2))==0
s=''.join(map(str,v));print(d['checksum'],zlib.crc32(s.encode()))
check(3,0,s)
d=C[1]['observations'][0]['json']
G={i:0 for i in range(64)};dom={i:set(range(1,9)) for i in range(64)}
for i,x in d['givens']: dom[i]={x}
cages=[(c['cells'],c['sum']) for c in d['cages']]
peers={i:{j for j in range(64) if j!=i and (i//8==j//8 or i%8==j%8)} for i in range(64)}
def prop(D):
    ch=True
    while ch:
        ch=False
        for i in range(64):
            if len(D[i])==1:
                x=next(iter(D[i]))
                for j in peers[i]:
                    if x in D[j]:
                        D[j]=D[j]-{x};ch=True
                        if not D[j]: return None
        for cells,t in cages:
            lo=[min(D[c]) for c in cells];hi=[max(D[c]) for c in cells]
            for k,c in enumerate(cells):
                nd={x for x in D[c] if sum(lo)-lo[k]+x<=t<=sum(hi)-hi[k]+x}
                if nd!=D[c]:
                    D[c]=nd;ch=True
                    if not nd: return None
    return D
sols=[]
def bt(D):
    D=prop(D)
    if D is None or len(sols)>1: return
    u=[i for i in range(64) if len(D[i])>1]
    if not u: sols.append(''.join(str(next(iter(D[i]))) for i in range(64)));return
    i=min(u,key=lambda i:len(D[i]))
    for x in D[i]:
        E=dict(D);E[i]={x};bt(E)
bt(dom);print(len(sols));check(3,1,sols[0])
