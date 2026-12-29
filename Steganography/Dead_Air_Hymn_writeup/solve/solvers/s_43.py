import ast,zlib,collections,sys
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def bloom(j):
    o={x['name']:x['json'] for x in j['observations']};d=o['short-reads.json'];br=L(o['paired-reads.json']['bridges'])
    k=int(d['k']);N=int(d['length']);an=d['anchor']
    rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'))
    can=lambda s:min(s,rc(s))
    c=collections.Counter(can(s) for s in L(d['reads']))
    m={s:round(v/int(d['nominal_depth'])) for s,v in c.items()};m={s:v for s,v in m.items() if v};assert sum(m.values())==N
    def check(seq):
        def pos(a):
            t=seq+seq[:k-1];i=t.find(a);r=[]
            while i>=0: r.append(i);i=t.find(a,i+1)
            return r
        for b in br:
            ok=False
            for a,c_ in ((b['left'],b['right']),(rc(b['right']),rc(b['left']))):
                if any(seq[(i+b['start_distance']+q)%N]==c_[q] for i in [] for q in []): pass
                if any(all(seq[(i+b['start_distance']+q)%N]==c_[q] for q in range(k)) for i in pos(a)): ok=True
            if not ok: return False
        return True
    sys.setrecursionlimit(5000)
    m[can(an)]-=1;sols=set();path=list(an);steps=[0]
    def rec(cur,n):
        steps[0]+=1
        if steps[0]>3e7 or len(sols)>3: return
        if n==N:
            s=''.join(path)
            if s[N:]==s[:k-1]:
                s=s[:N]
                if check(s): sols.add(s)
            return
        for b in 'ACGT':
            nx=cur[1:]+b;cn=can(nx)
            if m.get(cn,0)>0:
                m[cn]-=1;path.append(b);rec(nx,n+1);path.pop();m[cn]+=1
    rec(an,1)
    print('bloom steps',steps[0],'sols',len(sols))
    assert len(sols)==1
    return sols.pop()
def scar(j):
    d=j['observations'][0]['json'];al=d['alphabet'];n=int(d['original_length']);out=[]
    def ed(a,b):
        p=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            c=[i]
            for k,y in enumerate(b,1): c.append(min(p[k]+1,c[-1]+1,p[k-1]+(x!=y)))
            p=c
        return p[-1]
    for r in sorted(L(d['records']),key=lambda r:r['index']):
        crc=int(r.get('crc32'));sol=set()
        for cp in r['copies']:
            if len(cp)==n+1: base={cp[:i]+cp[i+1:] for i in range(len(cp))}
            else: base={cp[:i]+a+cp[i:] for i in range(len(cp)+1) for a in al}
            for s in base:
                b=s.encode()
                for i in range(n):
                    for a in al.encode():
                        t=b[:i]+bytes([a])+b[i+1:]
                        if zlib.crc32(t)==crc:
                            t=t.decode()
                            if all(ed(t,q)<=2 for q in r['copies']): sol.add(t)
            if sol: break
        assert len(sol)==1,sol;out.append(sol.pop())
    return ''.join(out)
SOLVERS={'Circular Bloom: Repeated Islands':bloom,'Scarred Inscription':scar}
