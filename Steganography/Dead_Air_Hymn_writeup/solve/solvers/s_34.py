import ast,itertools,random,hashlib
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def cell(j):
    d=j['observations'][0]['json'];p=int(d['p']);pr=L(d['probes']);h=d['answer_sha256']
    for order in itertools.permutations(range(3)):
        A=[];y=[]
        for r in pr: A.append([r[order[0]],r[order[1]]]);y.append(r[order[2]])
        s=solve_mod(A[:2],y[:2],p)
        if s and all((s[0]*u+s[1]*v)%p==w for (u,v),w in zip(A,y)):
            a,b=s;S=int(d['terminal'])
            for u in reversed(L(d['inputs'])): S=(S-b*u)*pow(a,-1,p)%p
            if hashlib.sha256(str(S).encode()).hexdigest()==h: return str(S)
    raise Exception('fail')
def mirror(j):
    d=j['observations'][0]['json'];h=d['answer_sha256'];res=[]
    for p,s,q,a,b,t,c in L(d['rows']):
        v=[v for v in range(p) if (v*v-s*v+q)%p==0 and (a*v*v+b*v)%p==t and (v**3+3*v+5)%p==c]
        if len(v)==1: res.append((p,v[0]))
    rng=random.Random(1)
    for it in range(20000):
        x=0;M=1
        for p,r in (res if it==0 else rng.sample(res,len(res))):
            x+=M*((r-x)*pow(M,-1,p)%p);M*=p
            if M>1<<112: break
        if x<1<<105 and hashlib.sha256(str(x).encode()).hexdigest()==h: return str(x)
    raise Exception(('fail',len(res)))
SOLVERS={'Feedback Cell':cell,'Residue Mirror':mirror}
