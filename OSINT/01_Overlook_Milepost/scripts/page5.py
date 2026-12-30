from lib import *
from collections import defaultdict,Counter
e=json.load(open('n5.txt'))['evidence'][0]['json'];M=10007;f={}
for d in sorted({c[0] for c in e['calibration']}):
    c=Counter((s,(l-s*g)%M) for D,g,l in e['calibration'] if D==d for s in range(2,8));print(d,c.most_common(2));f[d]=c.most_common(1)[0][0]
ev=defaultdict(list)
for d,i,l in e['logs']:
    s,b=f[d];ev[i].append((l-b)*pow(s,-1,M)%M)
tm={}
for i,v in ev.items():
    c=Counter(v).most_common();print(i,c)
    if c[0][1]>1 and 1000<=c[0][0]<=4000: tm[i]=c[0][0]
a=','.join(sorted(tm,key=tm.get));t=unlock(6,a);print(a)
if t: open('a5','w').write(a);show(t,12000)
