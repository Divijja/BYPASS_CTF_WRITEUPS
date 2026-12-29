def ransac(rows,p,n,bad,seed=3):
    random.seed(seed)
    for it in range(100000):
        s=solve_mod(random.sample(rows,n),p,n)
        if s is not None and sum(sum(a*b for a,b in zip(s,r[:n]))%p!=r[n] for r in rows)<=bad:return s
    raise Exception('ransac')
def composite(D,spec):
    o=D['observations.json'];p=o['p'];pr=o['probes'];d=len(pr[0][0])
    M=[ransac([list(x)+[1,y[i]] for x,y in pr],p,d+1,5) for i in range(d)]
    out=[]
    for t in o['target']:
        out+=gauss_any([M[i][:d]+[(t[i]-M[i][d])%p] for i in range(d)],p,d)
    a=bytes(out).rstrip(b'\0').decode();assert H(a)==o['answer_sha256'],a;return a
SOLVERS['Composite Register']=composite
def congr(D,spec):
    o=D['observations.json'];x=[0]*5;M=1
    for t in o['tables']:
        p=t['p'];s=ransac([list(r) for r in t['rows']],p,5,3)
        x=[v+M*((w-v)*pow(M,-1,p)%p) for v,w in zip(x,s)];M*=p
    return ','.join(map(str,x))
SOLVERS['Congruence Matrix']=congr
