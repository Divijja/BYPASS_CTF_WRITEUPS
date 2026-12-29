def projective(D,spec):
    o=D['observations.json'];p=o['p'];pr=o['probes']
    def app(M,x):
        a,b,c,d=M
        n,dn=(a,c) if x==p else ((a*x+b)%p,(c*x+d)%p)
        return n*pow(dn,-1,p)%p if dn else p
    fin=[(x,y) for x,y in pr if x<p and y<p];random.seed(4)
    for it in range(3000):
        rows=[[x,1,-x*y%p,-y%p] for x,y in random.sample(fin,3)]
        M=None
        s=solve_mod([r[:3]+[-r[3]%p] for r in rows],p,3)
        if s:M=s+[1]
        if not M:continue
        if (M[0]*M[3]-M[1]*M[2])%p and sum(app(M,x)!=y for x,y in pr)<=9:break
    else:raise Exception('proj')
    inv={app(M,x):x for x in range(p+1)}
    a=bytes(inv[t] for t in o['target']).rstrip(b'\0').decode();assert H(a)==o['answer_sha256'];return a
SOLVERS['Projective Alphabet']=projective
def mirrors(D,spec):
    b=D['bench.json'];m=D['mirrors.json'];lo,hi=b['prime_interval']
    ps=[p for p in range(lo,hi+1) if all(p%q for q in range(2,257)) and sum((x*y+z)%p!=r for x,y,z,r in b['register_tests'])==b['register_faults']]
    assert len(ps)==1,ps;p=ps[0];tc=b['tag_calibration']
    for (x1,t1),(x2,t2) in itertools.combinations(tc,2):
        if (x1-x2)%p==0:continue
        g=(t1-t2)*pow(x1-x2,-1,p)%p;c=(t1-g*x1)%p
        if g and sum((g*x+c)%p!=t for x,t in tc)==b['tag_faults']:break
    else:raise Exception('tag')
    d=m['degree'];e=m['corrupted_pairs'];rows=[((r['tag']-c)*pow(g,-1,p)%p,r['pair']) for r in m['rows'] if r['pair']]
    S=bw([(x,sum(q)%p) for x,q in rows],p,d,e);Pr=bw([(x,q[0]*q[1]%p) for x,q in rows],p,2*d,e)
    S2=[0]*(2*d+1)
    for i in range(d+1):
        for j in range(d+1):S2[i+j]=(S2[i+j]+S[i]*S[j])%p
    Dq=[(u-4*v)%p for u,v in zip(S2,Pr)]
    lead=sqrt_mod(Dq[2*d],p)
    R_=[0]*(d+1);R_[d]=lead;iv=pow(2*lead,-1,p)
    for i in range(d-1,-1,-1):
        k=d+i;s=sum(R_[u]*R_[k-u] for u in range(i+1,d) if 0<=k-u<=d);R_[i]=(Dq[k]-s)*iv%p
    h=pow(2,-1,p);A=[(s+r)*h%p for s,r in zip(S,R_)];B=[(s-r)*h%p for s,r in zip(S,R_)];A,B=sorted([A,B])
    ev=lambda cf,x:sum(v*pow(x,i,p) for i,v in enumerate(cf))%p
    bad=sorted(x for x,q in rows if sorted(q)!=sorted([ev(A,x),ev(B,x)]));assert len(bad)==e,len(bad)
    j=lambda l:','.join(map(str,l))
    return '%d,%d,%d|'%(p,g,c)+j(A)+'|'+j(B)+'|'+j(bad)
from sympy.ntheory import sqrt_mod
SOLVERS['Field of Mirrors']=mirrors
