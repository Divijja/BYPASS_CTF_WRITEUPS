from chain import *; from util import *; from nono import *
A,B=load(6)['cryptograms']
o=obs(A)['observations.json'];w=o['width']
rows={}
for y,px,mk in o['rows']:
    q=[p^(mk^17) for p in px]
    rows[y]=q[::-1] if y&1 else q
flat=[v for y in sorted(rows) for v in rows[y]]
a1=''.join(o['alphabet'][flat[i]] for i in o['indices']);print(a1,sha(a1)==o['answer_sha256'])
a2=solve_nono(obs(B)['damaged-clues.json']);print(a2[:48])
submit(6,[a1,a2])
