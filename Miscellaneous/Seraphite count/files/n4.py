import json
exec(open('chain.py').read())
d=json.load(open('note4.json'))['evidence'][0]['json']
W,H=d['width'],d['height']; holes={tuple(h) for h in d['holes']}
free={(x,y) for x in range(W) for y in range(H)}-holes
pl={}
for k,s in d['pieces'].items():
    o=set()
    for f in (1,-1):
        c=[(f*x,y) for x,y in s]
        for r in range(4):
            c=[(-y,x) for x,y in c]; mx=min(x for x,y in c); my=min(y for x,y in c)
            o.add(frozenset((x-mx,y-my) for x,y in c))
    pl[k]=[p for p in {frozenset((x+a,y+b) for x,y in s2) for s2 in o for a in range(W) for b in range(H)} if p<=free and tuple(d['anchors'][k]) in p]
    other={tuple(v) for j,v in d['anchors'].items() if j!=k}
    pl[k]=[p for p in pl[k] if not p&other]
sols=[]
def search(cov,rem,ch):
    if len(sols)>1: return
    if not rem:
        if cov==free: sols.append(dict(ch))
        return
    opts={c:[] for c in free-cov}
    best=None
    for k in rem:
        v=[p for p in pl[k] if not p&cov]
        if not v: return
        for p in v:
            for c in p: opts[c].append((k,p))
        if best is None or len(v)<len(best): best=[(k,p) for p in v]
    for c,v in opts.items():
        if len(v)<len(best): best=v
    for k,p in best:
        ch[k]=p; search(cov|p,rem-{k},ch); del ch[k]
search(frozenset(),frozenset(pl),{})
print('solutions',len(sols))
ans='|'.join(k+':'+','.join('%d.%d'%c for c in sorted(sols[0][k],key=lambda c:(c[1],c[0]))) for k in sorted(sols[0]))
json.dump(ans,open('a4.json','w'))
unlock(5,ans)
