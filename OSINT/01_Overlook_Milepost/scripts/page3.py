from lib import *
import itertools
from collections import Counter
e=json.load(open('n3.txt'))['evidence'][0]['json'];G=e['global'];out=[]
for s in sorted(e['scans'],key=lambda s:s['id']):
    c=Counter()
    for p in itertools.permutations(range(3)):
        for g in itertools.product((1,-1),repeat=3):
            for q in s['points']:
                r=[g[i]*q[p[i]] for i in range(3)]
                for w in G:c[p+g+tuple(w[i]-r[i] for i in range(3))]+=1
    print(c.most_common(2));out.append(s['id']+':'+','.join(map(str,c.most_common(1)[0][0])))
a=';'.join(out);print(a);t=unlock(4,a)
if t: open('a3','w').write(a);show(t,8000)
