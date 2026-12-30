from common import *
R=load(13);J=obs(R[0],'card.json')
mp=[]
for j in range(8):
    s,i,m=max((sum(((a>>i)&1)^m==((b>>j)&1) for a,b in J['samples']),i,m) for i in range(8) for m in (0,1));mp.append((i,m))
assert len({i for i,m in mp})==8
out=[0]*J['size']
for j,(i,m) in enumerate(mp):
    b=base64.b64decode(obs(R[0],f'planes/{j}.rle'));bits=[]
    for k in range(0,len(b),5): bits+=[b[k]]*int.from_bytes(b[k+1:k+5],'little')
    for n in range(J['size']): out[n]|=(bits[n]^m)<<i
out=bytes(out);print(hashlib.sha256(out).hexdigest()==J['archive_sha256']);a1=out[256:304].decode()
J=obs(R[1],'paired-shares.json');p=J['modulus'];rows=J['rows']
def solve(M,n):
    r=0;piv=[]
    for c in range(n):
        i=next((i for i in range(r,len(M)) if M[i][c]),None)
        if i is None: continue
        M[r],M[i]=M[i],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for j in range(len(M)):
            if j!=r and M[j][c]: f=M[j][c];M[j]=[(u-f*v)%p for u,v in zip(M[j],M[r])]
        piv.append(c);r+=1
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x
def bw(pts,k):
    for e in range((len(pts)-k)//2,-1,-1):
        M=[[pow(x,j,p) for j in range(k+e)]+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
        s=solve(M,k+2*e);Q=s[:k+e];E=s[k+e:]+[1];q=[0]*k
        for i in range(k-1,-1,-1):
            q[i]=Q[i+e]
            for j in range(e+1): Q[i+j]=(Q[i+j]-q[i]*E[j])%p
        if not any(Q) and sum(ev(q,x)!=y for x,y in pts)<=e: return q
def ev(q,x): return sum(c*pow(x,i,p) for i,c in enumerate(q))%p
rs=[(r['x'],r['unordered_pair']) for r in rows if r.get('unordered_pair')]
S_=bw([(x,(a+b)%p) for x,(a,b) in rs],8);Pr=bw([(x,a*b%p) for x,(a,b) in rs],15)
D=[-4*v%p for v in Pr]
for i,a in enumerate(S_):
    for j,b in enumerate(S_): D[i+j]=(D[i+j]+a*b)%p
lead=next(t for t in range(1,p) if t*t%p==D[14]);h=[0]*8;h[7]=lead
for k in range(6,-1,-1):
    acc=sum(h[i]*h[7+k-i] for i in range(k+1,7))%p
    h[k]=(D[7+k]-acc)*pow(2*lead,-1,p)%p
P=[(s+d)*pow(2,-1,p)%p for s,d in zip(S_,h)];Q=[(s-d)*pow(2,-1,p)%p for s,d in zip(S_,h)]
P,Q=sorted([P,Q]);bad=sorted(x for x,pr in rs if sorted(pr)!=sorted([ev(P,x),ev(Q,x)]));print(len(bad))
a2='|'.join(','.join(map(str,v)) for v in (P,Q,bad));print(a2)
advance(13,[a1,a2])
