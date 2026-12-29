import ast
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def lifts(j):
    d=j['observations'][0]['json'];x=[int(v) for v in L(d['terminal'])]
    for i,k,c in reversed(L(d['operations'])): x[i]-=c*x[k]**2
    return ','.join(map(str,x))
def roots(j):
    d=j['observations'][0]['json'];p=int(d['p']);c=L(d['coefficients'])
    out=[]
    for x in range(p):
        r=0
        for v in reversed(c): r=(r*x+v)%p
        if not r: out.append(x)
    assert len(out)==9
    return ','.join(map(str,out))
SOLVERS={'Integer Lifts':lifts,'Root Register':roots}
