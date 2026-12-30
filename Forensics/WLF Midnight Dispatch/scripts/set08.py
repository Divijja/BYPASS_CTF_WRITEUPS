from common import *
R=load(8);J=obs(R[0],'observations.json');print({k:(len(v) if isinstance(v,list) else v) for k,v in J.items()})
data=next(v for k,v in J.items() if k not in('probes','answer_sha256'))
results=[]
for swap in (0,1):
    pr=[(a,b) if not swap else (b,a) for a,b in J['probes']]  # (logical,physical)
    mp=[]
    for j in range(8):
        sc,i,m=max((sum(((a>>i)&1)^m==((b>>j)&1) for a,b in pr),i,m) for i in range(8) for m in (0,1));mp.append((i,m,sc))
    print(len(pr),mp)
    if len({i for i,m,s in mp})!=8: continue
    nib=[]
    for c in data:
        v=0
        for j,(i,m,s) in enumerate(mp): v|=(((c>>j)&1)^m)<<i
        bits=[(v>>k)&1 for k in range(7)]
        syn=0
        for k in range(7):
            if bits[k]: syn^=k+1
        if syn: bits[syn-1]^=1
        nib.append(bits[2]<<3|bits[4]<<2|bits[5]<<1|bits[6])
    out=bytes(nib[i]<<4|nib[i+1] for i in range(0,len(nib)-1,2)).rstrip(b'\0')
    print(out,hashlib.sha256(out).hexdigest()==J.get('answer_sha256'));results.append(out)
a1=results[-1] if len(results)==1 else next(r for r in results if hashlib.sha256(r).hexdigest()==J['answer_sha256'])
J=obs(R[1],'alignment.json');print({k:(len(v) if isinstance(v,list) else v) for k,v in J.items()})
A,B,S_,De,In=J['first'],J['second'],J['substitution'],J['deletion'],J['insertion']
n,m=len(A),len(B);C=[[10**18]*(m+1) for _ in range(n+1)];C[n][m]=0
def moves(i,j):
    if i<n: yield 'D',De[A[i]],i+1,j
    if j<m: yield 'I',In[B[j]],i,j+1
    if i<n and j<m: yield 'M',S_[A[i]][B[j]],i+1,j+1
for i in range(n,-1,-1):
    for j in range(m,-1,-1):
        for _,c,a,b in moves(i,j): C[i][j]=min(C[i][j],c+C[a][b])
i=j=0;s=''
while (i,j)!=(n,m):
    op,i,j=min((o,a,b) for o,c,a,b in moves(i,j) if c+C[a][b]==C[i][j]);s+=op
advance(8,[a1.decode(),f'{C[0][0]}|{s}'])
