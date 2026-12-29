from chain import *; from util import *
import collections
A,B=load(30)['cryptograms']
o=obs(A)['phase-mesh.json'];p=o['modulus'];N=o['nodes'];R=o['readings']
adj=collections.defaultdict(list)
for r in R: adj[r['b']].append((r['a'],r['delta']));adj[r['a']].append((r['b'],-r['delta']))
an,av=o['anchor'];ph={an:av}
for n,d in adj[an]: ph[n]=(av-d)%p
for it in range(50):
    for n in N:
        if n!=an: ph[n]=collections.Counter((ph[m]+d)%p for m,d in adj[n] if m in ph).most_common(1)[0][0]
bad=sorted(r['id'] for r in R if (ph[r['b']]-ph[r['a']]-r['delta'])%p)
print(len(bad),o['faults']);a1=','.join(str(ph[n]) for n in N)+'|'+','.join(bad)
o=obs(B)['echo-ranges.json'];V=collections.defaultdict(list)
for a,b,h in o['replicates']: V[tuple(sorted((a,b)))].append(h)
D={k:collections.Counter(v).most_common(1)[0][0] for k,v in V.items()}
par={l:frozenset([l]) for l in o['leaves']};merges=[]
for (a,b),h in sorted(D.items(),key=lambda kv:kv[1]):
    if par[a]!=par[b]:
        u=par[a]|par[b]
        for l in u: par[l]=u
        merges.append((h,u))
assert len({h for h,_ in merges})==31
ok=all(D[tuple(sorted((a,b)))]==min(h for h,u in merges if a in u and b in u) for a,b in D);print(ok,len(merges))
a2=';'.join(f"{h}:"+','.join(sorted(u)) for h,u in merges)
submit(30,[a1,a2])
