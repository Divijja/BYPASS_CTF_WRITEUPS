import numpy as np, sys, json
exec(open('m.py').read().split("Dist=np.array")[0])
sys.setrecursionlimit(10000)
# edges N,W,S,E
cand=[[set(int(i) for i in np.where(S[n][1][e]<=2)[0]) for e in range(4)] for n in range(100)]
grid=[None]*100; lab={}
used=set(); usedidx=set(); sols=[]
def opts(p):
    r,c=divmod(p,10); out=[]
    for n in range(100):
        if n in used: continue
        a=cand[n]
        if (0 in a[0])!=(r==0) and r==0: continue
        # N
        if r==0:
            if 0 not in a[0]: continue
            N=[0]
        else:
            up=lab[(p-10,2)]; 
            if up not in a[0]: continue
            N=[up]
        if c==0:
            if 0 not in a[1]: continue
        else:
            if lab[(p-1,3)] not in a[1]: continue
        for s in ([0] if r==9 else a[2]-{0}):
            if s not in a[2]: continue
            for e in ([0] if c==9 else a[3]-{0}):
                if e not in a[3]: continue
                cost=S[n][1][2][s]+S[n][1][3][e]
                out.append((cost,n,s,e))
    return sorted(out)
nodes=0
def rec(p):
    global nodes
    nodes+=1
    if nodes>3_000_000: raise SystemExit('limit')
    if p==100:
        sols.append(list(grid)); return len(sols)>=20
    for cost,n,s,e in opts(p):
        grid[p]=n; used.add(n); lab[(p,2)]=s; lab[(p,3)]=e
        add={x for x in (s,e) if x}; usedidx.update(add)
        if rec(p+1): return True
        used.discard(n); usedidx.difference_update(add)
    return False
rec(0)
print('solutions',len(sols),'nodes',nodes, len(set(map(tuple,sols))))
g=sols[0]
for r in range(10): print(g[10*r:10*r+10])
print([sum(a!=b for a,b in zip(g,h)) for h in sols])
data=b''.join(S[n][2][10:] for n in g)
L=int.from_bytes(data[:2],'big'); print(L,len(data))
open('../receipt.bin','wb').write(data[2:2+L])
json.dump({'grid':g,'serial':[int.from_bytes(S[n][2][:2],'big') for n in g],'costs':[[int.from_bytes(S[n][2][2+2*i:4+2*i],'big') for i in range(4)] for n in g]},open('../wall.json','w'))
R=set(b''.join(S[n][2][10:] for n in h)[2:2+L] for h in sols); print('distinct receipts',len(R))
json.dump(sols,open('../sols.json','w'))
