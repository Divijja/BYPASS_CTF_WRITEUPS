from lib import *
import itertools
e=json.load(open('n11.txt'))['evidence'][0]['json'];Q=[(sum(1<<v for v in q['vertices']),q['left_count']) for q in e['quotas']];b=[]
for c in itertools.combinations(range(1,22),10):
    m=1|sum(1<<v for v in c)
    if all((m&q).bit_count()==k for q,k in Q): b.append((sum(w for u,v,w in e['edges'] if (m>>u^m>>v)&1),(0,)+c))
b.sort();print(b[:3]);a=f'{b[0][0]}|'+','.join(map(str,b[0][1]));t=unlock(12,a)
if t: open('a11','w').write(a);show(t,24000)
