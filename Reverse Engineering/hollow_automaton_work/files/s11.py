def halfr(D,spec):
    o=D['observations.json'];F=collections.defaultdict(collections.Counter);G=collections.defaultdict(collections.Counter)
    for p,c in o['probes']:
        F[p&15][(p>>4)^(c>>4)]+=1;G[c>>4][(p&15)^(c&15)]+=1
    F={k:v.most_common(1)[0][0] for k,v in F.items()};G={k:v.most_common(1)[0][0] for k,v in G.items()}
    out=''
    for c in o['target']:
        L=c>>4;R=(c&15)^G[L];out+=chr(((L^F[R])<<4)|R)
    assert H(out)==o['answer_sha256'],out;return out
SOLVERS['Two Half-Rounds']=halfr
def gauss_any(rows,p,n):
    M=[r[:] for r in rows];r=0;piv=[]
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]),None)
        if k is None:continue
        M[r],M[k]=M[k],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c];M[i]=[(a-f*b)%p for a,b in zip(M[i],M[r])]
        piv.append(c);r+=1
    assert not any(M[i][n] for i in range(r,len(M))),'inconsistent'
    x=[0]*n
    for i,c in enumerate(piv):x[c]=M[i][n]
    return x
def pdiv(a,b,p):
    a=a[:];q=[0]*max(1,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    for i in range(len(a)-len(b),-1,-1):
        q[i]=a[i+len(b)-1]*iv%p
        for j,v in enumerate(b):a[i+j]=(a[i+j]-q[i]*v)%p
    r=a[:len(b)-1]
    while r and not r[-1]:r.pop()
    return q,r
def rational(D,spec):
    o=D['fractional.json'];p=o['prime'];n,d,e=o['numerator_degree'],o['denominator_degree'],o['faults'];rows=o['rows']
    M=[[pow(x,i,p) for i in range(n+e+1)]+[-y*pow(x,i,p)%p for i in range(d+e)]+[y*pow(x,d+e,p)%p] for x,y in rows]
    s=gauss_any(M,p,n+d+2*e+1)
    P=s[:n+e+1];W=s[n+e+1:]+[1]
    a,b=W,P
    while b:
        while b and not b[-1]:b=b[:-1]
        if not b:break
        a,b=b,pdiv(a,b,p)[1]
    Eg=[v*pow(a[-1],-1,p)%p for v in a]
    N,r1=pdiv(P,Eg,p);Dn,r2=pdiv(W,Eg,p);assert not r1 and not r2
    while len(N)>n+1:assert N.pop()==0
    assert len(Dn)==d+1
    ev=lambda c,x:sum(v*pow(x,i,p) for i,v in enumerate(c))%p
    bad=sorted(x for x,y in rows if ev(N,x)!=y*ev(Dn,x)%p);assert len(bad)==e,len(bad)
    j=lambda l:','.join(map(str,l))
    return j(N)+'|'+j(Dn)+'|'+j(bad)
SOLVERS['Rational Refraction']=rational
