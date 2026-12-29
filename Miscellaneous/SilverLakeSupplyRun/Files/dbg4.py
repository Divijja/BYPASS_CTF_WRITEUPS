import json
from collections import Counter,defaultdict
d=json.load(open('rec11.json'));c=d['cases'][0]
print([o['name'] for o in c['observations']])
T=c['observations'][0]['json']['traces']
print(Counter(len(t['inputs']) for t in T))
F=defaultdict(Counter);S=defaultdict(Counter)
for t in T:
    F[t['start'],t['inputs'][0]][t['outputs'][0]]+=1
    S[t['start'],t['inputs'][:2]][t['outputs'][1]]+=1
print(len(F),all(len(v)==1 for v in F.values()))
print(len(S),Counter(tuple(sorted(v.values(),reverse=True)) for v in S.values()))
