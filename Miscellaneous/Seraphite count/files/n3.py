import json,itertools
exec(open('chain.py').read())
d=json.load(open('note3.json'))['evidence'][0]['json']
print(list(d.keys()), d.get('givens'))
lines=[[8*r+c for c in range(8)] for r in range(8)]+[[8*r+c for r in range(8)] for c in range(8)]
D=[set(range(1,9)) for _ in range(64)]
g=d.get('givens',d.get('sparse_givens',[]))
for it in (g.items() if isinstance(g,dict) else g):
    k,v=(it['cell'],it['digit']) if isinstance(it,dict) else it; D[int(k)]={v}
def prop(D):
    while True:
        before=sum(map(len,D))
        for L in lines:
            for x in range(1,9):
                w=[i for i in L if x in D[i]]
                if not w: return False
                if len(w)==1: D[w[0]]={x}
            for i in L:
                if len(D[i])==1:
                    v=next(iter(D[i]))
                    for j in L:
                        if j!=i: D[j]=D[j]-{v}
                        if not D[j]: return False
        for cg in d['cages']:
            cs=cg['cells']; sup=[set() for _ in cs]; asg=[]
            def rec(k,s):
                if k==len(cs):
                    if s==cg['sum']:
                        for a,v in zip(sup,asg): a.add(v)
                    return
                i=cs[k]
                for v in D[i]:
                    if s+v>cg['sum'] or any(v==asg[m] and (i//8==cs[m]//8 or i%8==cs[m]%8) for m in range(k)): continue
                    asg.append(v);rec(k+1,s+v);asg.pop()
            rec(0,0)
            for i,s in zip(cs,sup):
                if not s: return False
                D[i]=s
        if sum(map(len,D))==before: return True
sols=[]
def search(D):
    if len(sols)>1 or not prop(D): return
    u=[i for i in range(64) if len(D[i])>1]
    if not u: sols.append(D);return
    i=min(u,key=lambda i:len(D[i]))
    for v in D[i]:
        E=list(D);E[i]={v};search(E)
search(D)
print('solutions',len(sols))
ans=''.join(str(next(iter(x))) for x in sols[0])
json.dump(ans,open('a3.json','w'))
unlock(4,ans)
