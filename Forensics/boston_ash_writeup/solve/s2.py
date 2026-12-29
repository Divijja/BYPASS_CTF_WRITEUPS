import sys,json,zlib,itertools;sys.path.append('.');import L
P=L.load(2);j=json.loads(P[0][1]['chronology.json']);E=j['events'];prec=j['precedence'];G=j['groups']
def closure():
    before={e:set() for e in E}
    for a,b in prec:before[b].add(a)
    for _ in E:
        for e in E:
            for x in list(before[e]):before[e]|=before[x]
    return before
B=closure();after={e:{x for x in E if e in B[x]} for e in E}
opts=[]
for g in G:
    o=[]
    mem=sorted(g['members'])
    for c in itertools.permutations(range(24),4):
        if sum(c)==g['slot_sum'] and sum((i+1)*p for i,p in enumerate(c))==g['weighted']:
            pos=dict(zip(mem,c))
            if all(len(B[m])<=pos[m]<=23-len(after[m]) for m in mem) and all(pos[a]<pos[b] for a in mem for b in mem if a in B[b]):o.append(pos)
    opts.append(o)
sols=[]
def bt(pos,used,rem):
    if not rem:
        o=sorted(pos,key=pos.get);s=','.join(o)
        if zlib.crc32(s.encode())==int(j['order_crc32']):sols.append(s)
        return
    best=None
    for g in rem:
        c=[x for x in opts[g] if not used&sum(1<<v for v in x.values()) and all((pos[m]<x[n]) if m in B[n] else (x[n]<pos[m]) if n in B[m] else True for n in x for m in pos)]
        if best is None or len(c)<len(best[1]):best=(g,c)
    g,c=best
    for x in c:
        bt({**pos,**x},used|sum(1<<v for v in x.values()),rem-{g})
bt({},0,frozenset(range(6)))
print(len(set(sols)));a0=sols[0]
j=json.loads(P[1][1]['inventory.json']);I=j['items'];cc=j['class_counts'];tm=int(j['total_mass']);tf=int(j['total_flux'])
print(len(I),cc)
cl=sorted({i['class'] for i in I});cc=dict(zip(cl,cc if isinstance(cc,list) else [cc[str(k)] for k in cl]))
def half(cls):
    res=[(0,0,())]
    for k in cls:
        it=[i for i in I if i['class']==k]
        res=[(m+sum(x['mass'] for x in c),f+sum(x['flux'] for x in c),ids+tuple(x['id'] for x in c)) for m,f,ids in res for c in itertools.combinations(it,cc[k])]
        print(' size',len(res))
    return res
sizes={k:len(list(itertools.combinations([i for i in I if i['class']==k],cc[k]))) if len(I)<200 else 0 for k in cl};print(sizes)
best=min((max(__import__('math').prod(sizes[k] for k in A),__import__('math').prod(sizes[k] for k in cl if k not in A)),A) for r in range(1,5) for A in itertools.combinations(cl,r))[1]
H={(m,f):ids for m,f,ids in half(best)}
sol=[H[(tm-m,tf-f)]+ids for m,f,ids in half([k for k in cl if k not in best]) if (tm-m,tf-f) in H]
print(len(sol))
L.save(2,a0+'\n'+','.join(sorted(sol[0])))
