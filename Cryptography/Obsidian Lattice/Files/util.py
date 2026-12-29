import itertools,random,hashlib
def sha(s): return hashlib.sha256(s if isinstance(s,bytes) else s.encode()).hexdigest()
def rref(M,n,p):
    M=[[v%p for v in r] for r in M];piv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c];M[i]=[(a-f*b)%p for a,b in zip(M[i],M[r])]
        piv.append(c);r+=1
    return M,piv
def solve(A,b,p):
    """particular solution of A x=b mod p, or None"""
    n=len(A[0]);M,piv=rref([list(r)+[v] for r,v in zip(A,b)],n+1,p)
    if n in piv: return None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x
def kernel(A,p):
    n=len(A[0]);M,piv=rref(A,n,p);out=[]
    for f in range(n):
        if f in piv: continue
        v=[0]*n;v[f]=1
        for i,c in enumerate(piv): v[c]=-M[i][f]%p
        out.append(v)
    return out
def bw(pts,deg,e,p):
    M=[];b=[]
    for x,y in pts:
        M.append([pow(x,i,p) for i in range(deg+e+1)]+[-y*pow(x,i,p) for i in range(e)]);b.append(y*pow(x,e,p))
    s=solve(M,b,p)
    if s is None: return None
    q=s[:deg+e+1];E=s[deg+e+1:]+[1];quo=[0]*(deg+1)
    for i in range(deg,-1,-1):
        quo[i]=q[i+e]%p
        for j in range(e+1): q[i+j]=(q[i+j]-quo[i]*E[j])%p
    if any(v%p for v in q): return None
    bad=[k for k,(x,y) in enumerate(pts) if (sum(c*pow(x,i,p) for i,c in enumerate(quo))-y)%p]
    return (quo,bad) if len(bad)<=e else None
def pdivmod(a,b,p):
    a=a[:];
    while b and b[-1]%p==0: b=b[:-1]
    q=[0]*max(1,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    for i in range(len(a)-len(b),-1,-1):
        q[i]=a[i+len(b)-1]*iv%p
        for j,v in enumerate(b): a[i+j]=(a[i+j]-q[i]*v)%p
    while a and a[-1]%p==0: a.pop()
    return q,a
def pgcd(a,b,p):
    while b: a,b=b,pdivmod(a,b,p)[1]
    return [v*pow(a[-1],-1,p)%p for v in a]
def peval(c,x,p):
    r=0
    for v in reversed(c): r=(r*x+v)%p
    return r
def rational(pts,dn,dd,e,p):
    M=[];v=[]
    for x,y in pts:
        M.append([pow(x,i,p) for i in range(dn+e+1)]+[-y*pow(x,i,p) for i in range(dd+e)]);v.append(y*pow(x,dd+e,p))
    s=solve(M,v,p)
    Q=s[:dn+e+1];W=s[dn+e+1:]+[1]
    G=pgcd(W,Q,p);N=pdivmod(Q,G,p)[0][:dn+1];D=pdivmod(W,G,p)[0][:dd+1]
    bad=sorted(x for x,y in pts if peval(D,x,p)*y%p!=peval(N,x,p))
    return N,D,bad
