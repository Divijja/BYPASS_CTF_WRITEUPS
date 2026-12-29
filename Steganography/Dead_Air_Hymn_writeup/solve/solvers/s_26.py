import ast,itertools,zlib
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def causal(j):
    d=j['observations'][0]['json'];ev=L(d['events']);pre=L(d['precedence']);gr=L(d['groups']);crc=int(d['order_crc32']);n=len(ev)
    # transitive closure for position bounds
    after={e:set() for e in ev};before={e:set() for e in ev}
    for a,b in pre: after[a].add(b)
    for k in ev:
        for i in ev:
            if k in after[i]: after[i]|=after[k]
    for a in ev:
        for b in after[a]: before[b].add(a)
    lo={e:len(before[e]) for e in ev};hi={e:n-1-len(after[e]) for e in ev}
    cands=[]
    for g in gr:
        m=sorted(g['members']);c=[]
        for a,b,cc in itertools.product(*[range(lo[x],hi[x]+1) for x in m[:3]]):
            dd=g['slot_sum']-a-b-cc;t=(a,b,cc,dd)
            if len(set(t))==4 and lo[m[3]]<=dd<=hi[m[3]] and a+2*b+3*cc+4*dd==g['weighted'] \
               and all(not(m[k] in after[m[i]] and t[i]>t[k]) for i in range(4) for k in range(4)):
                c.append(dict(zip(m,t)))
        cands.append(c)
    sols=set()
    def rec(pos,used,left):
        if not left:
            o=sorted(pos,key=pos.get);s=','.join(o)
            if zlib.crc32(s.encode())==crc: sols.add(s)
            return
        best=None
        for gi in left:
            v=[c for c in cands[gi] if not(used&set(c.values())) and all((b not in pos or p<pos[b]) if b in after[e] else (b not in pos or e not in after[b] or p>pos[b]) for e,p in c.items() for b in pos)]
            if best is None or len(v)<len(best[1]): best=(gi,v)
            if not v: return
        for c in best[1]:
            pos.update(c);rec(pos,used|set(c.values()),left-{best[0]})
            for k in c: del pos[k]
    rec({},set(),frozenset(range(len(gr))))
    assert len(sols)==1,len(sols)
    return sols.pop()
def seat(j):
    d=j['observations'][0]['json'];nm=L(d['names']);cs=L(d['constraints'])
    def ok(p,c):
        a,b=p[c['a']],p[c['b']];k=c['kind'];v=c.get('value')
        if k=='distance': return abs(a-b)==v
        if k=='before': return a<b
        if k=='parity': return abs(a-b)%2==v
        if k=='gap': return abs(a-b)>=v
        raise Exception(k)
    order=nm;by=[[c for c in cs if max(order.index(c['a']),order.index(c['b']))==i] for i in range(len(nm))]
    sols=[]
    def rec(i,p,free):
        if i==len(nm): sols.append(','.join(sorted(p,key=p.get)));return
        for s in list(free):
            p[order[i]]=s
            if all(ok(p,c) for c in by[i]): rec(i+1,p,free-{s})
            del p[order[i]]
    rec(0,{},set(range(len(nm))))
    assert len(sols)==1,sols[:3]
    return sols[0]
SOLVERS={'Causal Order':causal,'Fragmented Seating':seat}
