def rref(rows,n,p):
    r=[[a%p for a in x] for x in rows];piv=[];k=0
    for c in range(n):
        i=next((i for i in range(k,len(r)) if r[i][c]),None)
        if i is None: continue
        r[k],r[i]=r[i],r[k];v=pow(r[k][c],-1,p);r[k]=[a*v%p for a in r[k]]
        for j in range(len(r)):
            if j!=k and r[j][c]: f=r[j][c];r[j]=[(a-f*b)%p for a,b in zip(r[j],r[k])]
        piv.append(c);k+=1
    return r,piv
def null(rows,n,p):
    r,piv=rref(rows,n,p);B=[]
    for f in [c for c in range(n) if c not in piv]:
        v=[0]*n;v[f]=1
        for i,c in enumerate(piv): v[c]=-r[i][f]%p
        B.append(v)
    return B
def solve(rows,b,p):
    n=len(rows[0]);r,piv=rref([x+[y] for x,y in zip(rows,b)],n+1,p)
    if n in piv: return None
    v=[0]*n
    for i,c in enumerate(piv): v[c]=r[i][n]
    return v
def peval(c,x,p):
    v=0
    for a in reversed(c): v=(v*x+a)%p
    return v
def pdiv(a,b,p):
    a=a[:];q=[0]*max(len(a)-len(b)+1,0);inv=pow(b[-1],-1,p)
    for i in range(len(q)-1,-1,-1):
        q[i]=a[i+len(b)-1]*inv%p
        for j,x in enumerate(b): a[i+j]=(a[i+j]-q[i]*x)%p
    return q,a[:len(b)-1]
def pmul(a,b,p):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b): r[i+j]=(r[i+j]+x*y)%p
    return r
def bw(samples,deg,e,p):
    rows=[];rhs=[]
    for x,y in samples:
        rows.append([pow(x,i,p) for i in range(deg+e+1)]+[-y*pow(x,i,p)%p for i in range(e)]); rhs.append(y*pow(x,e,p)%p)
    v=solve(rows,rhs,p)
    if v is None: return None
    Q=v[:deg+e+1];E=v[deg+e+1:]+[1]
    f,rem=pdiv(Q,E,p)
    return f if not any(rem) else None
