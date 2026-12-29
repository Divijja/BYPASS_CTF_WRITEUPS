from lib import *
import itertools,random
c=load(11);s=ob(c[0]);p=257
def run(xs,a,b,S,ys=None,inv=False):
    out=[]
    for v in xs:
        if inv:
            x=(v-b-S)*pow(a,-1,p)%p;y=v;out.append(x)
        else:
            x=v;y=(a*x+b+S)%p;out.append(y)
        S=(3*S+5*x+y)%p
    return out
x0,y0=s['probes'][0][0][0],s['probes'][0][1][0]
sols=[]
for a in range(1,p):
    for b in range(1,p):
        S=(y0-a*x0-b)%p
        if S and all(run(x,a,b,S)==y for x,y in s['probes']):sols.append((a,b,S))
print(sols)
a1=bytes(run(s['target'],*sols[0],inv=True)).decode();print(a1,hashlib.sha256(a1.encode()).hexdigest()==s['answer_sha256'])
B=ob(c[1],0);M=ob(c[1],1)
def isprime(n):return all(n%i for i in range(2,int(n**.5)+1))
lo,hi=B['prime_interval']
P=[q for q in range(lo,hi+1) if isprime(q) and sum((a*b+c_-r)%q!=0 for a,b,c_,r in B['register_tests'])==B['register_faults']]
print(P);P=P[0]
for (x1,t1),(x2,t2) in itertools.combinations(B['tag_calibration'],2):
    if x1==x2:continue
    g=(t1-t2)*pow(x1-x2,-1,P)%P;h=(t1-g*x1)%P
    if g and sum((g*x+h)%P!=t for x,t in B['tag_calibration'])==B['tag_faults']:break
def bw(rows,k,e):
    A=[[pow(x,j,P) for j in range(k+e)]+[-y*pow(x,j,P)%P for j in range(e)]+[y*pow(x,e,P)%P] for x,y in rows]
    cols=k+2*e;rk=0;piv=[]
    for c_ in range(cols):
        pr=next((i for i in range(rk,len(A)) if A[i][c_]),None)
        if pr is None:continue
        A[rk],A[pr]=A[pr],A[rk];inv=pow(A[rk][c_],-1,P);A[rk]=[v*inv%P for v in A[rk]]
        for i in range(len(A)):
            if i!=rk and A[i][c_]:
                f=A[i][c_];A[i]=[(v-f*w)%P for v,w in zip(A[i],A[rk])]
        piv.append(c_);rk+=1
    s_=[0]*cols
    for i,c_ in enumerate(piv):s_[c_]=A[i][-1]
    Q=s_[:k+e];El=s_[k+e:]+[1];q=[0]*k
    for i in range(k-1,-1,-1):
        q[i]=Q[i+e]
        for j,v in enumerate(El):Q[i+j]=(Q[i+j]-q[i]*v)%P
    assert not any(Q)
    return q
ev=lambda f,x:sum(c_*pow(x,i,P) for i,c_ in enumerate(f))%P
rows=[((r['tag']-h)*pow(g,-1,P)%P,r['pair']) for r in M['rows']]
d=M['degree'];k=M['corrupted_pairs']
S=bw([(x,(u+v)%P) for x,(u,v) in rows],d+1,k)
Q=bw([(x,u*v%P) for x,(u,v) in rows],2*d+1,k)
D=[0]*(2*d+1)
for i in range(d+1):
    for j in range(d+1):D[i+j]=(D[i+j]+S[i]*S[j])%P
D=[(a-4*q)%P for a,q in zip(D,Q)]
def sq(a):return next(r for r in range(P) if r*r%P==a)
r=[0]*(d+1);r[d]=sq(D[2*d]);inv=pow(2*r[d],-1,P)
for i in range(d-1,-1,-1):
    cur=sum(r[a]*r[d+i-a] for a in range(i+1,d) )%P
    r[i]=(D[d+i]-cur)*inv%P
h2=pow(2,-1,P)
f=[(a+b)*h2%P for a,b in zip(S,r)];gg=[(a-b)*h2%P for a,b in zip(S,r)]
bad=sorted(x for x,(u,v) in rows if sorted([u,v])!=sorted([ev(f,x),ev(gg,x)]))
print(len(bad))
assert len(bad)==k
j=lambda l:','.join(map(str,l))
u,v=sorted([f,gg])
a2=f'{P},{g},{h}|{j(u)}|{j(v)}|{j(bad)}';print(a2)
nxt(11,a1,a2)
