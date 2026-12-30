import sys;sys.path.insert(0,'.')
from el import *
from la import *
import random
from collections import Counter
A,B=load(12);e=A['observations'][0]['json'];p=e['modulus'];K=e['order'];T=e['traces'];random.seed(1)
def go(c,s,n):
    s=list(s)
    for _ in range(n):s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
    return s[K:]
while True:
    t=random.sample(T,K);c,N=solve([x[:K][::-1] for x in t],[x[K] for x in t],p)
    if N or c is None:continue
    if all(sum(a!=b for a,b in zip(go(c,x[:K],7),x[K:]))==1 for x in T[:6]):break
print(Counter(sum(a!=b for a,b in zip(go(c,x[:K],7),x[K:])) for x in T))
J=lambda v:','.join(map(str,v));a1=J(c)+'|'+J(go(c,e['terminal_seed'],32));print(a1)
e=B['observations'][0]['json'];p=e['modulus'];N=e['nodes'];R=e['readings'];a0,v0=e['anchor'];D={}
for r in R:D[r['a'],r['b']]=r['delta'];D[r['b'],r['a']]=-r['delta']%p
X={}
for n in N:
    if n==a0:X[n]=v0;continue
    X[n]=(v0+Counter([(D[a0,k]+D[k,n])%p for k in N if k not in(a0,n)]+[D[a0,n]]).most_common(1)[0][0])%p
for _ in range(5):
    for n in N[1:]:X[n]=Counter((X[k]+D[k,n])%p for k in N if k!=n).most_common(1)[0][0]
bad=sorted(r['id'] for r in R if (X[r['b']]-X[r['a']]-r['delta'])%p);print(len(bad),e['faults'])
a2=J(X[n] for n in N)+'|'+J(bad)
json.dump([a1,a2],open('a12.json','w'));print(unlock(13,[a1,a2]) is not None);show(13)
