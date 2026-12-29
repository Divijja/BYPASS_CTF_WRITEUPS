import ast,random,hashlib
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def half(j):
    d=j['observations'][0]['json'];pr=L(d['probes'])
    for swap in (0,1):
        sp=(lambda b:(b&15,b>>4)) if swap else (lambda b:(b>>4,b&15))
        F={};G={}
        for i,o in pr:
            l,r=sp(i);l2,r2=sp(o)
            if F.setdefault(r,l^l2)!=l^l2 or G.setdefault(l2,r^r2)!=r^r2: break
        else:
            out=''
            for t in L(d['target']):
                l2,r2=sp(t);r=r2^G[l2];l=l2^F[r]
                out+=chr((r<<4|l) if swap else (l<<4|r))
            if hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256']: return out
    raise Exception('fail')
def projective(j):
    d=j['observations'][0]['json'];p=int(d['p']);pr=L(d['probes']);rng=random.Random(1)
    def ap(m,x):
        a,b,c,e=m
        n,dn=(a,c) if x==p else ((a*x+b)%p,(c*x+e)%p)
        return p if dn%p==0 else n*pow(dn,-1,p)%p
    def row(x,y):
        if x==p: return [0,0,1,0] if y==p else [1,0,-y,0]
        if y==p: return [0,0,x,1]
        return [x,1,-x*y,-y]
    def null(A):
        M=[[v%p for v in r] for r in A];piv=[];r=0
        for c in range(4):
            q=next((i for i in range(r,len(M)) if M[i][c]),None)
            if q is None: continue
            M[r],M[q]=M[q],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
            for i in range(len(M)):
                if i!=r and M[i][c]:
                    f=M[i][c];M[i]=[(a-f*b)%p for a,b in zip(M[i],M[r])]
            piv.append(c);r+=1
        free=[c for c in range(4) if c not in piv]
        if len(free)!=1: return None
        x=[0]*4;x[free[0]]=1
        for i,c in enumerate(piv): x[c]=-M[i][free[0]]%p
        return x
    while True:
        q=rng.sample(pr,3);m=null([row(x,y) for x,y in q])
        if m and (m[0]*m[3]-m[1]*m[2])%p and sum(ap(m,x)!=y for x,y in pr)==9: break
    inv={ap(m,x):x for x in range(p+1)}
    return ''.join(chr(inv[t]) for t in L(d['target']))
SOLVERS={'Two Half-Rounds':half,'Projective Alphabet':projective}
