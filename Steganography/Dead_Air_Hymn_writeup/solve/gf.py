def solve_mod(A,b,p):
    n=len(A[0]);M=[[v%p for v in r]+[c%p] for r,c in zip(A,b)]
    piv=[];row=0
    for c in range(n):
        q=next((r for r in range(row,len(M)) if M[r][c]),None)
        if q is None: continue
        M[row],M[q]=M[q],M[row];iv=pow(M[row][c],-1,p);M[row]=[v*iv%p for v in M[row]]
        for r in range(len(M)):
            if r!=row and M[r][c]:
                f=M[r][c];M[r]=[(a-f*v)%p for a,v in zip(M[r],M[row])]
        piv.append(c);row+=1
    if any(M[r][n] for r in range(row,len(M))): return None
    x=[0]*n
    for r,c in enumerate(piv): x[c]=M[r][n]
    return x
def trim(a):
    while a and a[-1]==0: a.pop()
    return a
def pdivmod(a,b,p):
    a=trim([v%p for v in a]);b=trim([v%p for v in b]);q=[0]*max(0,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        s=len(a)-len(b);f=a[-1]*iv%p;q[s]=f
        for i,v in enumerate(b): a[s+i]=(a[s+i]-f*v)%p
        trim(a)
    return q,a
def pgcd(a,b,p):
    a=trim([v%p for v in a]);b=trim([v%p for v in b])
    while b: a,b=b,pdivmod(a,b,p)[1]
    iv=pow(a[-1],-1,p);return [v*iv%p for v in a]
def pev(c,x,p):
    r=0
    for v in reversed(c): r=(r*x+v)%p
    return r

def bw(pts,k,e,p):
    A=[];b=[]
    for x,y in pts:
        A.append([pow(x,i,p) for i in range(k+e)]+[-y*pow(x,i,p) for i in range(e)]);b.append(y*pow(x,e,p))
    s=solve_mod(A,b,p)
    if s is None: return None
    Q=s[:k+e];E=s[k+e:]+[1]
    f,r=pdivmod(Q,E,p)
    if r: return None
    return (f+[0]*k)[:k]
def msqrt(a,p):
    a%=p
    if a==0: return 0
    if pow(a,(p-1)//2,p)!=1: return None
    q=p-1;s=0
    while q%2==0:q//=2;s+=1
    z=2
    while pow(z,(p-1)//2,p)!=p-1:z+=1
    m,c,t,r=s,pow(z,q,p),pow(a,q,p),pow(a,(q+1)//2,p)
    while t!=1:
        i=0;u=t
        while u!=1:u=u*u%p;i+=1
        b=pow(c,1<<(m-i-1),p);m,c,t,r=i,b*b%p,t*b*b%p,r*b%p
    return r
def psqrt(D,n,p):
    r=[0]*(n+1);r[n]=msqrt(D[2*n],p);iv=pow(2*r[n],-1,p)
    for k in range(n-1,-1,-1):
        s=sum(r[i]*r[n+k-i] for i in range(k+1,n)if k<n+k-i<=n)
        r[k]=(D[n+k]-s)*iv%p
    sq=[0]*(2*n+1)
    for i in range(n+1):
        for l in range(n+1): sq[i+l]=(sq[i+l]+r[i]*r[l])%p
    assert sq==[v%p for v in D]
    return r
