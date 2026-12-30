from lib import *
e=json.load(open('n15.txt'))['evidence'][0]['json'];P=e['pieces'];W=9
free={(x,y) for x in range(W) for y in range(W)}-{tuple(h) for h in e['holes']}
print(len(free),sum(map(len,P.values())))
anc={k:tuple(v) for k,v in e['anchors'].items()};pl={}
for k,c in P.items():
    s=set()
    for t in range(8):
        q=[(x,y) for x,y in c]
        if t&4:q=[(-x,y) for x,y in q]
        for _ in range(t&3):q=[(y,-x) for x,y in q]
        for (u,v) in q:
            f=frozenset((x-u+anc[k][0],y-v+anc[k][1]) for x,y in q)
            if f<=free and not any(anc[o] in f for o in anc if o!=k): s.add(f)
    pl[k]=s
sols=[]
def r(rem,left,got):
    if not left:sols.append(dict(got));return
    k=min(left,key=lambda k:sum(f<=rem for f in pl[k]))
    for f in pl[k]:
        if f<=rem:got[k]=f;r(rem-f,left-{k},got);del got[k]
r(frozenset(free),frozenset(P),{});print(len(sols))
for s in sols:
  for K in((lambda c:(c[1],c[0])),(lambda c:c)):
    a='|'.join(k+':'+','.join(f'{x}.{y}' for x,y in sorted(s[k],key=K)) for k in sorted(s));t=unlock(16,a)
    if t: open('a15','w').write(a);print(a);show(t,24000);raise SystemExit
