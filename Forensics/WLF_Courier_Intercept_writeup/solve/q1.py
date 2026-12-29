exec(open('chain.py').read())
j=json.loads(page(1,open('token.txt').read()))
d=j['evidence'][0]['json'];p=d['modulus']
rows=[(r['x'],r['unordered_pair']) for r in d['rows'] if r['unordered_pair']]
def solve(A,b):
    M=[r+[v] for r,v in zip(A,b)];n=len(A[0]);piv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r];iv=pow(M[r][c],-1,p);M[r]=[x*iv%p for x in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c];M[i]=[(x-f*y)%p for x,y in zip(M[i],M[r])]
        piv.append(c);r+=1
    assert not any(M[i][n] for i in range(r,len(M)))
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x
ev=lambda c,x: sum(a*pow(x,i,p) for i,a in enumerate(c))%p
def bw(pts,k,e):
    A=[];b=[]
    for x,y in pts:
        A.append([pow(x,i,p) for i in range(k+e)]+[-y*pow(x,i,p)%p for i in range(e)]);b.append(y*pow(x,e,p)%p)
    s=solve(A,b);Q=s[:k+e];E=s[k+e:]+[1]
    q=[0]*k
    for i in range(k-1,-1,-1):
        q[i]=Q[i+e]
        for t,v in enumerate(E): Q[i+t]=(Q[i+t]-q[i]*v)%p
    assert not any(Q)
    return q
S=bw([(x,(a+b)%p) for x,(a,b) in rows],8,9)
M=bw([(x,a*b%p) for x,(a,b) in rows],15,9)
def mul(a,b):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for t,y in enumerate(b): r[i+t]=(r[i+t]+x*y)%p
    return r
D2=[(a-4*b)%p for a,b in zip(mul(S,S),M)]
def sq(v): return next(i for i in range(p) if i*i%p==v)
deg=max(i for i,v in enumerate(D2) if v);assert deg%2==0;m=deg//2
D=[0]*(m+1);D[m]=sq(D2[deg])
for i in range(m-1,-1,-1):
    cur=mul(D,D)[m+i];D[i]=(D2[m+i]-cur)*pow(2*D[m],-1,p)%p
assert mul(D,D)==D2[:2*m+1]
D+=[0]*(8-len(D));h=pow(2,-1,p)
P=[(s+d)*h%p for s,d in zip(S,D)];Q=[(s-d)*h%p for s,d in zip(S,D)]
bad=sorted(x for x,(a,b) in rows if sorted((a,b))!=sorted((ev(P,x),ev(Q,x))))
assert len(bad)==9 and P[7] and Q[7] and P[7]!=Q[7]
f=lambda v:','.join(map(str,v))
a,b=sorted([P,Q]);ans=f(a)+'|'+f(b)+'|'+f(bad)
open('ans1.txt','w').write(ans);print(ans)
print(page(2,ans))
