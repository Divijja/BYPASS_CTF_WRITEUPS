import json,itertools
exec(open('chain.py').read())
j=json.load(open('note11.json'))['evidence'][0]['json']
print({k:(v if k!='edges' else len(v)) for k,v in j.items()})
Q=j.get('quota_groups',j.get('quotas',j.get('groups')))
def qs(q):
    if isinstance(q,dict): return q.get('vertices',q.get('members')),q.get('left',q.get('count',q.get('left_count')))
    return q[0],q[1]
Q=[qs(q) for q in Q]
best=None
for c in itertools.combinations(range(1,22),10):
    L=(0,)+c;s=set(L)
    if any(len(s.intersection(v))!=k for v,k in Q):continue
    w=sum(w for u,v,w in j['edges'] if (u in s)!=(v in s))
    if best is None or (w,L)<best: best=(w,L)
a='%d|'%best[0]+','.join(map(str,best[1]));print(a)
json.dump(a,open('a11.json','w'))
unlock(12,a)
