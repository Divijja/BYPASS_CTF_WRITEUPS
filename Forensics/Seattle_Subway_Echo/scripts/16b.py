import sys;sys.path.insert(0,'.')
from el import *
import random,itertools,numpy as np
A,B=load(16);e=A['observations'][0]['json'];random.seed(1)
mo=[()]+[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
f=[sum(all(x>>i&1 for i in m)<<k for k,m in enumerate(mo)) for x in range(256)]
T=e['examples'];an=[]
for j in range(8):
    eq=[(f[x],y>>j&1) for x,y in T];best=(999,0)
    for _ in range(400):
        random.shuffle(eq);pv={}
        for m,b in eq:
            for q in sorted(pv,reverse=True):
                if m>>q&1:m^=pv[q][0];b^=pv[q][1]
            if m:pv[m.bit_length()-1]=(m,b)
            if len(pv)==37:break
        s=0
        for q in sorted(pv):
            m,b=pv[q]
            if ((m&s).bit_count()&1)^b:s|=1<<q
        best=min(best,(sum(((m&s).bit_count()&1)!=b for m,b in eq),s))
    an.append(best)
print([b[0] for b in an]);P=[sum(((f[x]&s).bit_count()&1)<<j for j,(_,s) in enumerate(an)) for x in range(256)];print(len(set(P)))
m=bytes(P.index(c) for c in e['ciphertext']);print(m,zlib.crc32(m)==e['crc32']);a1=m.decode()+'|'+bytes(P).hex()
e=B['observations'][0]['json'];R=e['rows'];F=np.array([r['features'] for r in R],float);Y=np.array([r['output'] for r in R],float);rs=np.random.default_rng(1);sol=set()
for i,j in itertools.combinations(range(6),2):
    X=np.c_[np.ones(len(R)),F,F[:,i]*F[:,j]]
    for _ in range(1500):
        s=rs.choice(len(R),8,replace=False)
        try:w=np.linalg.solve(X[s],Y[s])
        except np.linalg.LinAlgError:continue
        w=w.round()
        if abs(w).max()<=15 and w[7] and (X@w!=Y).sum()<=14:sol.add((i,j,tuple(map(int,w)),tuple(sorted(R[k]['id'] for k in np.nonzero(X@w!=Y)[0]))))
print(sol);(i,j,w,b),=sol;a2=f'{i},{j}|'+','.join(map(str,w))+'|'+','.join(b)
json.dump([a1,a2],open('a16.json','w'));print(unlock(17,[a1,a2]) is not None);show(17)
