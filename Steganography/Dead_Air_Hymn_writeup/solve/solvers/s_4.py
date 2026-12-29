import itertools,zlib,ast
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def cages(j):
    d=j['observations'][0]['json'];n=int(d['size']);cg=L(d['cages']);giv=dict(L(d['givens']))
    full=(1<<n)-1
    cl=[[] for _ in range(n*n)]
    for i,c in enumerate(cg):
        for x in c['cells']: cl[x].append(i)
    dom=[full]*(n*n)
    for k,v in giv.items(): dom[k]=1<<(v-1)
    peers=[{y for y in range(n*n) if y!=x and (y//n==x//n or y%n==x%n)} for x in range(n*n)]
    def vals(m): return [v+1 for v in range(n) if m>>v&1]
    def prop(dom):
        ch=True
        while ch:
            ch=False
            for x in range(n*n):
                m=dom[x]
                if not m: return False
                if m&(m-1)==0:
                    for y in peers[x]:
                        if dom[y]&m:
                            dom[y]&=~m;ch=True
                            if not dom[y]: return False
            for c in cg:
                cells=c['cells'];s=c['sum']
                lo=[min(vals(dom[x])) for x in cells];hi=[max(vals(dom[x])) for x in cells]
                for i,x in enumerate(cells):
                    a=s-(sum(hi)-hi[i]);b=s-(sum(lo)-lo[i]);m=dom[x]
                    for v in vals(m):
                        if v<a or v>b: m&=~(1<<(v-1))
                    if m!=dom[x]:
                        dom[x]=m;ch=True
                        if not m: return False
            for grp in [[r*n+c for c in range(n)] for r in range(n)]+[[r*n+c for r in range(n)] for c in range(n)]:
                for v in range(n):
                    w=[x for x in grp if dom[x]>>v&1]
                    if not w: return False
                    if len(w)==1 and dom[w[0]]!=1<<v: dom[w[0]]=1<<v;ch=True
        return True
    sols=[]
    def search(dom):
        if len(sols)>1 or not prop(dom): return
        o=[(bin(m).count('1'),x) for x,m in enumerate(dom) if m&(m-1)]
        if not o: sols.append(dom);return
        _,x=min(o)
        for v in vals(dom[x]):
            d=dom[:];d[x]=1<<(v-1);search(d)
    search(dom);assert len(sols)==1,len(sols)
    return ''.join(str(vals(m)[0]) for m in sols[0])
def telegraph(j):
    d=j['observations'][0]['json']
    pl={k:v for k,v in L(d['partial_lengths']).items()};miss=sorted(k for k,v in pl.items() if v is None)
    er=L(d['erased_length_multiset']);n=int(d['lanes']);tx=d['transmitted_bits'];win=L(d['burst_windows']);bl=L(d['burst_lengths'])
    N=len(tx);ln=int(d['plaintext_length']);crc=int(d['crc32'])
    order=[];
    for lane in range(n): order+=range(lane,N,n)
    inv=[0]*N
    for i,p in enumerate(order): inv[p]=i
    tables=[]
    for perm in set(itertools.permutations(er)):
        full=dict(pl);full.update(zip(miss,perm))
        code=0;prev=0;t={}
        for ch,l in sorted(full.items(),key=lambda kv:(kv[1],kv[0])):
            code<<=l-prev;prev=l
            if code>>l: break
            t[(l,code)]=ch;code+=1
        else: tables.append((perm,t,max(full.values())))
    opts=[[(s,l) for l in bl for s in range(a,b-l+1)] for a,b in win]
    bits=[int(c) for c in tx]
    found=set()
    for e1 in opts[0]:
      for e2 in opts[1]:
        b=bits[:]
        for s,l in (e1,e2):
            for i in range(s,s+l): b[i]^=1
        src=[b[inv[p]] for p in range(N)]
        for perm,t,mx in tables:
            out=[];c=0;l=0;bad=False
            for bit in src:
                c=c*2+bit;l+=1
                ch=t.get((l,c))
                if ch: out.append(ch);c=0;l=0
                elif l>mx: bad=True;break
            if not bad and l==0 and len(out)==ln:
                s=''.join(out)
                if zlib.crc32(s.encode())==crc: found.add((s,e1,e2,perm))
    assert len(found)==1,found
    s,e1,e2,perm=found.pop()
    return f"{s}|{e1[0]}:{e1[1]},{e2[0]}:{e2[1]}|"+','.join(f'{c}:{l}' for c,l in zip(miss,perm))
SOLVERS={'Cipher Cages':cages,'Broken Telegraph: Lost Codebook':telegraph}
