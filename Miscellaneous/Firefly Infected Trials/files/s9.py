from lib import *
x=load(9)['data'];n=int(x['variables']) if not isinstance(x['variables'],int) else x['variables']
def solve(a):
    for c in x['clauses']:
        pass
    changed=True
    while changed:
        changed=False
        for c in x['clauses']:
            if any(a.get(abs(l)-1)==(l>0) for l in c):continue
            u=[l for l in c if abs(l)-1 not in a]
            if not u:return
            if len(u)==1:a[abs(u[0])-1]=u[0]>0;changed=True
    if len(a)==n:yield [int(a[i]) for i in range(n)];return
    v=next(i for i in range(n) if i not in a)
    for b in (0,1):
        yield from solve({**a,v:bool(b)})
k=0
for s in solve({i:bool(v) for i,v in x['fixed']}):
    k+=1
    if dec(8,s):print(k);submit(9,s);break
else:print('no',k)
