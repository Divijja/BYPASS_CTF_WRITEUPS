import ast,random,hashlib
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def statebus(j):
    d=j['observations'][0]['json'];T={(s,o):(i,n) for s,i,o,n in L(d['probes'])};s=0;out=''
    for o in L(d['target']): i,s=T[s,o];out+=str(i)
    assert hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']
    return out
def cong(j):
    d=j['observations'][0]['json'];rng=random.Random(1);x=[0]*5;M=1
    for t in L(d['tables']):
        p=t['p'];R=t['rows']
        for it in range(100000):
            q=rng.sample(R,5);s=solve_mod([r[:5] for r in q],[r[5] for r in q],p)
            if s and sum(sum(a*b for a,b in zip(r,s))%p!=r[5]%p for r in R)==3: break
        else: raise Exception('fail')
        x=[a+M*((b-a)*pow(M,-1,p)%p) for a,b in zip(x,s)];M*=p
    out=','.join(map(str,x))
    assert hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']
    return out
SOLVERS={'State Bus':statebus,'Congruence Matrix':cong}
