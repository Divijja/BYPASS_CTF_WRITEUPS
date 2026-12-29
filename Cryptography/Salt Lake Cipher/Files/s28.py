from h import *; from lib import *; import random
o=get(28)['observations'];p=o['p'];A,B,C,Dm=(o[k] for k in 'ABCD');n=6
CR=[];cb=[]
for i in range(n):
    for j in range(n):
        CR.append([C[i][k] if l==j else 0 for k in range(n) for l in range(n)]);cb.append(Dm[i][j])
X0=solve(CR,cb,p);N=null(CR,36,p);k=len(N);print('free',k)
eq=[];rhs=[]
for i in range(n):
    for j in range(n):
        r=[A[i][a]*A[b][j]%p for a in range(n) for b in range(n)]
        eq.append([sum(x*y for x,y in zip(r,v))%p for v in N]);rhs.append((B[i][j]-sum(x*y for x,y in zip(r,X0)))%p)
if k==0:
    try: submit(28,[X0[i:i+6] for i in range(0,36,6)])
    except AssertionError: submit(28,X0)
    raise SystemExit
for it in range(200000):
    s=random.sample(range(36),k)
    t=solve([eq[i] for i in s],[rhs[i] for i in s],p)
    if t is None: continue
    good=sum(sum(a*b for a,b in zip(e,t))%p==c for e,c in zip(eq,rhs))
    if good>=29: break
X=[(X0[i]+sum(t[m]*N[m][i] for m in range(k)))%p for i in range(36)]
print(good,it)
try: submit(28,[X[i:i+6] for i in range(0,36,6)])
except AssertionError: submit(28,X)
