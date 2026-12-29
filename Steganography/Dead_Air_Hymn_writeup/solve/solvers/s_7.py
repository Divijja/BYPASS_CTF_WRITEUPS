import ast,itertools,hashlib,zlib,collections
def L(v):
    return ast.literal_eval(v) if isinstance(v,str) else v
def placement(j):
    d=j['observations'][0]['json'];D=L(d['distance']);P=L(d['placement']);W=L(d['interaction']);n=len(P)
    best=[10**18,[]]
    cur=[None]*n
    def rec(un,free,cost):
        if not un:
            if cost<best[0]: best[0]=cost;best[1]=[cur[:]]
            elif cost==best[0]: best[1].append(cur[:])
            return
        asg=[k for k in range(n) if cur[k] is not None]
        md=min((D[a][b] for a in free for b in free if a<b),default=0)
        lb=cost;choice=None
        opts={}
        for i in un:
            o=[]
            for s in free:
                if P[i][s] is None: continue
                c=P[i][s]+sum(W[i][k]*D[s][cur[k]] for k in asg)
                nd=sorted(D[s][t] for t in free if t!=s)
                ws=sorted((W[i][k] for k in un if k!=i),reverse=True)
                o.append((c+sum(a*b for a,b in zip(ws,nd))/2,c,s))
            if not o: return
            o.sort();opts[i]=o;lb+=o[0][0]
        if lb>best[0]: return
        i=max(un,key=lambda i:(opts[i][1][0]-opts[i][0][0]) if len(opts[i])>1 else 1e9)
        for h,c,s in opts[i]:
            if cost+c+ (lb-cost-opts[i][0][0]) >best[0]: continue
            cur[i]=s;rec(un-{i},free-{s},cost+c);cur[i]=None
    rec(frozenset(range(n)),frozenset(range(n)),0)
    assert len(best[1])==1,len(best[1])
    return ','.join(map(str,best[1][0]))+'|'+str(best[0])
def echo(j):
    o={x['name']:x['json'] for x in j['observations']};d=o['compound-traces.json'];r=o['recording.json']
    states=L(d['states']);al=d['input_symbols'];tr=L(d['traces'])
    out={}
    for t in tr:
        k=(t['start'],t['inputs'][0]);assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
    assert len(out)==len(states)*len(al),len(out)
    votes=collections.defaultdict(collections.Counter)
    for t in tr:
        s,i=t['start'],t['inputs']
        for q in states:
            if out[(q,i[1])]==t['outputs'][1]: votes[(s,i[0])][q]+=1
    nxt={k:v.most_common(1)[0][0] for k,v in votes.items()}
    def mism(nxt,t):
        s=t['start'];m=[]
        for p,(a,ob) in enumerate(zip(t['inputs'],t['outputs'])):
            if out[(s,a)]!=ob: m.append(p)
            s=nxt[(s,a)]
        if s!=t['end']: m.append('end')
        return m
    badc=collections.Counter(str(x) for t in tr for x in mism(nxt,t))
    assert all(k=='1' for k in badc),badc
    enc=L(r['encoded'])
    s=r['initial'];seq=''
    for b in enc:
        c=[a for a in al if out[(s,a)]==b];assert len(c)==1
        seq+=c[0];s=nxt[(s,c[0])]
    assert s==r['terminal']
    crc=int(r['crc32'])
    print('crc ok',zlib.crc32(seq.encode())==crc,zlib.crc32(bytes(enc))==crc)
    tbl='\n'.join(f'{q},{a},{out[(q,a)]},{nxt[(q,a)]}' for q in sorted(states) for a in al)
    return seq+'|'+hashlib.sha256(tbl.encode()).hexdigest()
SOLVERS={'Coupled Placement':placement,'State Echo':echo}
