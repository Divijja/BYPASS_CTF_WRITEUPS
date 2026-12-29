from chain import *; from util import *
A,B=load(11)['cryptograms']
o=obs(A)['observations.json']
bl=[(a[i:i+7],b[i:i+7]) for a,b in o['probes'] for i in range(0,len(a),7)]
def cons(i,j):
    f={};g={}
    for a,b in bl:
        if f.setdefault(a[i],b[j])!=b[j] or g.setdefault(b[j],a[i])!=a[i]: return None
    return g
perm=[];S={}
for j in range(7):
    c=[i for i in range(7) if cons(i,j)];assert len(c)==1;perm.append(c[0])
    S.update(cons(c[0],j))
t=o['target'];out=''
for k in range(0,len(t),7):
    blk=['?']*7
    for j in range(7): blk[perm[j]]=S.get(t[k+j],'?')
    out+=''.join(blk)
a1=out[:o['length']];print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['budgets.json'];it=o['items'];bud=o['budgets']
def half(L):
    r=[(0,0,0,0,())]
    for x in L: r+=[(a+x['costs'][0],b+x['costs'][1],c+x['costs'][2],v+x['value'],ids+(x['id'],)) for a,b,c,v,ids in r]
    return r
import numpy as np
L=half(it[:12]);R=half(it[12:]);RA=np.array([r[:4] for r in R]);best=(-1,())
for a,b,c,v,ids in L:
    if a>bud[0] or b>bud[1] or c>bud[2]: continue
    ok=(RA[:,0]<=bud[0]-a)&(RA[:,1]<=bud[1]-b)&(RA[:,2]<=bud[2]-c)
    m=RA[ok,3].max();tot=v+int(m)
    if tot<best[0]: continue
    for i in np.nonzero(ok&(RA[:,3]==m))[0]:
        s=tuple(sorted(ids+R[i][4]))
        if tot>best[0] or s<best[1]: best=(tot,s)
a2=f"{best[0]}|"+','.join(best[1]);print(a2)
submit(11,[a1,a2])
