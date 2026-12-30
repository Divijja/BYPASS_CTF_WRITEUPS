import json,itertools
exec(open('chain.py').read())
j=json.load(open('note13.json'))['evidence'][0]['json']
L,R,C=j['left_preferences'],j['right_preferences'],j['costs']
best=None
for p in itertools.permutations(range(9)):
    inv=[0]*9
    for i,r in enumerate(p):inv[r]=i
    if any(R[r].index(i)<R[r].index(inv[r]) for i in range(9) for r in L[i][:L[i].index(p[i])]):continue
    c=sum(C[i][p[i]] for i in range(9))
    if best is None or (c,p)<best:best=(c,p)
a='%d|'%best[0]+','.join(map(str,best[1]));print(a)
json.dump(a,open('a13.json','w'))
unlock(14,a)
