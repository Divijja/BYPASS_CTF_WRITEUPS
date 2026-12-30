import random,numpy as np
exec(open('nx.py').read())
e=json.load(open('n9.json'))['evidence'][0]['json']
ms=e['measurements'];A=np.array([m['mask'] for m in ms],float);y=np.array([m['reading'] for m in ms],float)
T=[];t=[]
for r in range(6):T.append([1 if i//6==r else 0 for i in range(36)]);t.append(e['row_totals'][r])
for c in range(6):T.append([1 if i%6==c else 0 for i in range(36)]);t.append(e['column_totals'][c])
T=np.array(T,float);t=np.array(t,float)
random.seed(1);found=set()
for it in range(100000):
    i=random.sample(range(len(ms)),27)
    w=np.linalg.lstsq(np.vstack([A[i],T]),np.concatenate([y[i],t]),rcond=None)[0]
    g=np.rint(w)
    if g.min()<0 or g.max()>e['max_cell'] or (T@g!=t).any():continue
    if (A@g!=y).sum()<=e['faults']:
        found.add(''.join(str(int(v)) for v in g)+'|'+','.join(sorted(ms[k]['id'] for k in np.nonzero(A@g!=y)[0])));break
print(found,it)
for a in found:submit(10,a)
