import json,random
import numpy as np
exec(open('chain.py').read())
j=json.load(open('note9.json'))['evidence'][0]['json']
cal=j['label_calibration'];n=25
perm=[]
for s in range(n):
    sc=[sum(o[s]==i[v] for i,o in cal) for v in range(n)]
    assert max(sc)>=13 and sorted(sc)[-2]<13; perm.append(sc.index(max(sc)))
assert len(set(perm))==n
X=np.array([t['probe'] for t in j['probe_tests']],float);Y=np.array([t['measured'] for t in j['probe_tests']],float)
random.seed(0);A={}
for s in range(n):
    v=perm[s];y=Y[:,s]
    for it in range(5000):
        r=random.sample(range(75),27)
        c=np.linalg.lstsq(X[r],y[r],rcond=None)[0]
        b=np.rint(c)
        if ((b==0)|(b==1)).all() and b[v]==0:
            m=int((X@b!=y).sum())
            if m<=6: A[v]=b;break
    assert v in A,s
assert all(A[a][b]==A[b][a] for a in range(n) for b in range(n))
e=sorted('V%02d>V%02d'%(a,b) for a in range(n) for b in range(a+1,n) if A[a][b])
a=','.join(e)+'|'+','.join(map(str,perm))
json.dump(a,open('a9.json','w'))
unlock(10,a)
