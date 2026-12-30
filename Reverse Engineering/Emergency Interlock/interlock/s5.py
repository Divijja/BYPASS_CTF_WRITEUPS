import collections,hashlib,zlib
exec(open('nx.py').read())
ev={e['name']:e['json'] for e in json.load(open('n5.json'))['evidence']}
T=ev['compound-traces.json']['traces'];R=ev['recording.json'];S=ev['compound-traces.json']['states']
out={}
for t in T:
    k=(t['start'],t['inputs'][0]);assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
print(len(out))
groups=collections.defaultdict(set)
for t in T:groups[(t['start'],t['inputs'])].add(t['outputs'][1])
def solve(soft):
    def status(d,t):
        s=t['start']
        for k,(a,o) in enumerate(zip(t['inputs'],t['outputs'])):
            if out[s,a]!=o and not (k==1 and (soft=='all' or len(groups[t['start'],t['inputs']])>1)):return False,None
            if (s,a) not in d:return True,(s,a)
            s=d[s,a]
        return s==t['end'],None
    def prop(d,dom):
        while True:
            pend=collections.defaultdict(list)
            for t in T:
                ok,v=status(d,t)
                if not ok:return None
                if v:pend[v].append(t)
            if not pend:return d,None,None
            best=None
            for v,ts in pend.items():
                c=[]
                for x in S:
                    d[v]=x
                    if all(status(d,t)[0] for t in ts):c.append(x)
                    del d[v]
                if not c:return None
                if best is None or len(c)<len(best[1]):best=(v,c)
                if len(c)==1:break
            if len(best[1])>1:return d,best[0],best[1]
            d[best[0]]=best[1][0]
    sols=[]
    def rec(d):
        r=prop(d,None)
        if r is None:return
        d,v,c=r
        if v is None:sols.append(dict(d));return
        for x in c:
            if len(sols)>20:return
            rec({**d,v:x})
    rec({})
    return sols
sols=solve('all');print(len(sols),[len(x) for x in sols])
for d in sols:
    missing=[(s,a) for s in S for a in 'ABCD' if (s,a) not in d]
    if missing:print('missing',missing);continue
    cur={R['initial']:['']}
    paths=[(R['initial'],'')]
    for o in R['encoded']:
        paths=[(d[s,a],p+a) for s,p in paths for a in 'ABCD' if out[s,a]==o]
        assert len(paths)<1000
    tab='\n'.join(f'{s},{a},{out[s,a]},{d[s,a]}' for s in S for a in 'ABCD')
    for s,p in paths:
        if s==R['terminal'] and zlib.crc32(p.encode())==R['crc32']:
            ans=p+'|'+hashlib.sha256(tab.encode()).hexdigest();print(ans);submit(6,ans)
