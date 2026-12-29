import ast,collections
from gf import *
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def dendrite(j):
    d=j['observations'][0]['json'];c=collections.defaultdict(collections.Counter)
    for a,b,h in L(d['replicates']): c[tuple(sorted((a,b)))][h]+=1
    E=sorted((v.most_common(1)[0][0],k) for k,v in c.items())
    cl={l:frozenset([l]) for l in L(d['leaves'])};out=[]
    for h,(a,b) in E:
        if cl[a]!=cl[b]:
            u=cl[a]|cl[b]
            for x in u: cl[x]=u
            out.append(f"{h}:{','.join(sorted(u))}")
    assert len(out)==len(cl)-1
    return ';'.join(out)
def parity(j):
    d=j['observations'][0]['json'];p=int(d['modulus']);n=int(d['degree_each']);e=int(d['bad_pairs'])
    rows=[(r['x'],r['unordered_pair']) for r in L(d['rows']) if r['unordered_pair']]
    S=bw([(x,sum(v)%p) for x,v in rows],n+1,e,p);R=bw([(x,v[0]*v[1]%p) for x,v in rows],2*n+1,e,p)
    S2=[0]*(2*n+1)
    for i in range(n+1):
        for k in range(n+1): S2[i+k]+=S[i]*S[k]
    D=psqrt([(S2[i]-4*R[i])%p for i in range(2*n+1)],n,p);h=(p+1)//2
    P=[(s+q)*h%p for s,q in zip(S,D)];Q=[(s-q)*h%p for s,q in zip(S,D)]
    bad=sorted(x for x,v in rows if sorted((pev(P,x,p),pev(Q,x,p)))!=sorted(t%p for t in v));assert len(bad)==e
    a,b=sorted([P,Q]);c=lambda v:','.join(map(str,v))
    return f"{c(a)}|{c(b)}|{c(bad)}"
SOLVERS={'Hidden Dendrite':dendrite,'Parity Cathedral: Twin Choirs':parity}
