import collections,itertools,hashlib,random
def bus(D,spec):
    o=D['observations.json'];A=o['assembly'];best=None
    for perm in itertools.permutations(range(4)):
        cnt=[collections.Counter(l[perm[s]]^p[s] for l,p in A) for s in range(4)]
        sc=sum(c.most_common(1)[0][1] for c in cnt)
        if best is None or sc>best[0]: best=(sc,perm,[c.most_common(1)[0][0] for c in cnt])
    _,perm,mask=best
    def dec(p):
        l=[0]*4
        for s in range(4): l[perm[s]]=p[s]^mask[s]
        return l
    ops=sorted({dec(p)[0] for p in o['program']})
    assert len(ops)==4,(ops,best)
    def run(s,k,a,b,c,inv=False):
        if k==0: assert not inv or a not in(b,c); s[a]^=s[b]^s[c]
        elif k==1: assert not inv or a not in(b,c); s[a]=(s[a]+(-1 if inv else 1)*(s[b]-s[c]))&255
        elif k==2:
            assert not inv or a!=b
            n=s[b]&7
            if inv:n=(-n)%8
            s[a]=((s[a]<<n)|(s[a]>>(8-n)))&255
        else: s[a],s[b]=s[b],s[a]
    for M in itertools.permutations(range(4)):
        m=dict(zip(ops,M));ok=True
        for before,ins,after in o['traces']:
            s=list(before)
            for i in ins:
                op,a,b,c=dec(i);run(s,m[op],a,b,c)
            if s!=after: ok=False;break
        if ok:
            s=list(o['terminal'])
            for i in reversed(o['program']):
                op,a,b,c=dec(i);run(s,m[op],a,b,c,True)
            a=bytes(s).hex()
            if hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256']: return a
    raise Exception('bus fail %s'%(best,))
SOLVERS['Physical Instruction Bus']=bus
def solve_mod(rows,p,n):
    M=[r[:] for r in rows];r=0
    for c in range(n):
        piv=next((i for i in range(r,len(M)) if M[i][c]),None)
        if piv is None: return None
        M[r],M[piv]=M[piv],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c];M[i]=[(x-f*y)%p for x,y in zip(M[i],M[r])]
        r+=1
    return [M[i][n] for i in range(n)]
def quad(D,spec):
    o=D['observations.json'];p=o['p'];P=o['probes']
    feat=[[1]+list(x)+[x[i]*x[j]%p for i,j in itertools.combinations(range(7),2)]+[y] for x,y in P]
    random.seed(1)
    for it in range(200000):
        s=solve_mod(random.sample(feat,29),p,29)
        if s and sum(sum(a*b for a,b in zip(s,f[:29]))%p==f[29] for f in feat)>=len(P)-18:
            a=','.join(map(str,s))
            assert hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256']
            return a
    raise Exception('quad')
SOLVERS['Sparse Quadratic Instrument']=quad
