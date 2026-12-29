import sys,json;sys.path.append('.');import L
from collections import Counter
h,F=L.load(1)[0];j=json.loads(F['phase-mesh.json']);p=j['modulus'];N=j['nodes'];a,v=j['anchor'];R=j['readings']
adj={n:[] for n in N}
for e in R:
    adj[e['b']].append((e['a'],e['delta']));adj[e['a']].append((e['b'],-e['delta']))
import random
best=10**9
for trial in range(3000):
    rng=random.Random(trial);q={a:v};todo=[n for n in N if n!=a]
    while todo:
        n=rng.choice(todo);todo.remove(n)
        m,d=rng.choice([(m,d) for m,d in adj[n] if m in q]) if True else (0,0)
        cnt=Counter((q[m]+d)%p for m,d in adj[n] if m in q)
        top=cnt.most_common(1)[0]
        q[n]=top[0] if top[1]>1 else (q[m]+d)%p
    for it in range(20):
        ch=False
        for n in N:
            if n==a:continue
            x=Counter((q[m]+d)%p for m,d in adj[n]).most_common(1)[0][0]
            ch|=x!=q[n];q[n]=x
        if not ch:break
    nb=sum((q[e['b']]-q[e['a']]-e['delta'])%p!=0 for e in R)
    if nb<best:best=nb;ph=dict(q);print(trial,nb,flush=True)
    if nb<=j['faults']:break
bad=sorted(e['id'] for e in R if (ph[e['b']]-ph[e['a']]-e['delta'])%p)
print(len(bad),j['faults'])
assert len(bad)==j['faults']
L.save(1,','.join(str(ph[n]) for n in N)+'|'+','.join(bad))
L.show(2)
