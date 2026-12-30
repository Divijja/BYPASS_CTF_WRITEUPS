from lib import *
from collections import Counter
E=json.load(open('n8.txt'))['evidence'];L=E[0]['json']['records'];R=E[1]['json'];T=[]
for j in range(5):
    c=Counter((i,s,r[j]-s*l[i]) for l,r in R['calibration'] for i in range(5) for s in(1,-1));print(c.most_common(2));T.append(c.most_common(1)[0][0])
o=[]
for l in sorted(L,key=lambda x:x['id']):
    m=[r['id'] for r in R['records'] if sum(s*l['signature'][i]+b==r['signature'][j] for j,(i,s,b) in enumerate(T))>=4]
    assert len(m)==1,m;o.append(l['id']+':'+m[0])
a=','.join(o);t=unlock(9,a);print(a)
if t: open('a8','w').write(a);show(t,16000)
