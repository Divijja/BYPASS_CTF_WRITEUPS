from ac import *; from util import *; import itertools,random
C=folio(16)['cryptograms']
d=C[0]['observations'][0]['json']
B=[(a[i:i+7],b[i:i+7]) for a,b in d['probes'] for i in range(0,len(a),7)]
def cons(i,j,m):
    m=dict(m)
    for a,b in B:
        if m.setdefault(b[i],a[j])!=a[j]: return None
    return m
for perm in itertools.permutations(range(7)):
    m={}
    for i in range(7):
        m=cons(i,perm[i],m)
        if m is None: break
    if m is not None and len(set(m.values()))==len(m): break
t=d['target'];out=''
for k in range(0,len(t),7):
    blk=['?']*7
    for i in range(7): blk[perm[i]]=m.get(t[k+i],'?')
    out+=''.join(blk)
print(out,len(m));check(16,0,out[:d['length']])
d=C[1]['observations'][0]['json'];p=1000003;R=d['rows'];B_=d['bound']
for a,b in itertools.combinations(range(6),2):
    rows=[[1]+r['features']+[r['features'][a]*r['features'][b]] for r in R];found=None
    for it in range(2000):
        sm=random.sample(range(len(R)),8)
        v=solve([rows[i] for i in sm],[R[i]['output'] for i in sm],p)
        if v is None: continue
        v=[x if x<=p//2 else x-p for x in v]
        if all(abs(x)<=B_ for x in v):
            bad=sorted(r['id'] for r,row in zip(R,rows) if sum(x*y for x,y in zip(row,v))!=r['output'])
            if len(bad)<=d['corrupt_rows']: found=(v,bad);break
    if found: print(a,b,found,len(found[1]));check(16,1,'%d,%d|'%(a,b)+j(found[0])+'|'+j(found[1]));break
