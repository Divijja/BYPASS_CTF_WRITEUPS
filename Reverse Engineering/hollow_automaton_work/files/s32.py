def column(D,spec):
    o=D['observations.json'];N=7
    X=[x[i:i+N] for x,y in o['probes'] for i in range(0,len(x),N)];Y=[y[i:i+N] for x,y in o['probes'] for i in range(0,len(y),N)]
    sols=[]
    def bt(j,perm,f,g):
        if j==N:sols.append((perm,f));return
        for i in range(N):
            if i in perm:continue
            f2,g2=dict(f),dict(g)
            if all(f2.setdefault(x[i],y[j])==y[j] and g2.setdefault(y[j],x[i])==x[i] for x,y in zip(X,Y)):bt(j+1,perm+[i],f2,g2)
    bt(0,[],{},{})
    for perm,f in sols:
        g={v:k for k,v in f.items()};t=o['target'];out=''
        for s in range(0,len(t),N):
            b=['']*N
            for j in range(N):b[perm[j]]=g[t[s+j]]
            out+=''.join(b)
        for a in(out[:int(o['length'])],out):
            if H(a)==o['answer_sha256']:return a
    raise Exception('column')
SOLVERS['Column Cipher']=column
def predicate(D,spec):
    o=D['observations.json']
    ops=sorted({i[0] for i in o['program']})
    def run(s,prog,m,inv):
        for op,a,b,c in (reversed(prog) if inv else prog):
            assert a!=b and a!=c
            if s[b]%m[op]<s[c]%m[op]:s[a]=(s[a]+(-s[b] if inv else s[b]))&255
            else:s[a]^=s[c]
        return s
    for p in itertools.permutations((3,5,7,11)):
        m=dict(zip(ops,p))
        if all(run(list(a),pr,m,False)==b for a,pr,b in o['probes']):
            a=bytes(run(list(o['terminal']),o['program'],m,True)).hex()
            if H(a)==o['answer_sha256']:return a
    raise Exception('pred')
SOLVERS['Predicate Machine']=predicate
