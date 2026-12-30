from lib import *
import itertools
x=load(8)['data'];T=set(x['true_minterms']);D=set(x['dont_care'])
cubes={}
for c in itertools.product('01-',repeat=5):
    s=''.join(c)
    cov={m for m in range(32) if all(ch=='-' or ch==format(m,'05b')[i] for i,ch in enumerate(s))}
    if cov<=T|D and cov&T:cubes[s]=cov
pr=[s for s,c in cubes.items() if not any(c<d for d in cubes.values())]
for k in range(1,15):
    sols=[]
    for comb in itertools.combinations(pr,k):
        if T<=set().union(*[cubes[s] for s in comb]):
            sols.append((sum(5-s.count('-') for s in comb),sorted(comb)))
    if sols:
        l,t=min(sols);submit(8,[k,l,t]);break
