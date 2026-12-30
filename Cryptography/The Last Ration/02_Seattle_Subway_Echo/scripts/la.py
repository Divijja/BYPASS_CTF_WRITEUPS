def solve(M,b,p):
    """one solution + nullspace of Mx=b mod p"""
    A=[[v%p for v in r]+[c%p] for r,c in zip(M,b)];n=len(M[0]);pv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(A)) if A[i][c]),None)
        if k is None:continue
        A[r],A[k]=A[k],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(x-f*y)%p for x,y in zip(A[i],A[r])]
        pv.append(c);r+=1
        if r==len(A):break
    if any(A[i][n] for i in range(r,len(A))):return None,None
    x=[0]*n
    for i,c in enumerate(pv):x[c]=A[i][n]
    N=[]
    for f in range(n):
        if f in pv:continue
        v=[0]*n;v[f]=1
        for i,c in enumerate(pv):v[c]=-A[i][f]%p
        N.append(v)
    return x,N
def ev(P,x,p):
    r=0
    for c in reversed(P):r=(r*x+c)%p
    return r
def trim(a):
    a=a[:]
    while a and a[-1]==0:a.pop()
    return a
def divmodp(a,b,p):
    a=trim(a);b=trim(b);q=[0]*max(1,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        f=a[-1]*iv%p;s=len(a)-len(b);q[s]=f
        for i,c in enumerate(b):a[i+s]=(a[i+s]-f*c)%p
        a=trim(a)
    return q,a
def gcd(a,b,p):
    a,b=trim(a),trim(b)
    while b:a,b=b,divmodp(a,b,p)[1]
    iv=pow(a[-1],-1,p);return [c*iv%p for c in a]
def bw(P,k,E,p):
    """k coeffs, up to E errors -> poly"""
    M=[[pow(x,i,p) for i in range(k+E)]+[-y*pow(x,i,p) for i in range(E)] for x,y in P]
    s,N=solve(M,[y*pow(x,E,p) for x,y in P],p)
    if s is None:return None
    q,r=divmodp(s[:k+E],s[k+E:]+[1],p)
    return None if r else (q+[0]*k)[:k]
def mul(a,b,p):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):r[i+j]=(r[i+j]+x*y)%p
    return r
def sqrtp(a,p):
    a%=p
    if p<200000:return next((r for r in range(p//2+1) if r*r%p==a),None)
def psqrt(d,p):
    d=trim(d);n=(len(d)-1)//2;r=[0]*(n+1);r[n]=sqrtp(d[-1],p)
    if len(d)%2==0 or r[n] is None:return None
    iv=pow(2*r[n],-1,p)
    for i in range(n-1,-1,-1):
        s=sum(r[j]*r[n+i-j] for j in range(i+1,n) if 0<=n+i-j<=n)
        r[i]=(d[n+i]-s)*iv%p
    return r if mul(r,r,p)==d else None
