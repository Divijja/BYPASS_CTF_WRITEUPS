from t0 import *
x=data(2);P=x['modulus']
def solve(A,b):
    n=len(A[0]);M=[r+[v] for r,v in zip(A,b)];piv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]%P),None)
        if k is None:continue
        M[r],M[k]=M[k],M[r];iv=pow(M[r][c],-1,P);M[r]=[v*iv%P for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c];M[i]=[(a-f*d)%P for a,d in zip(M[i],M[r])]
        piv.append(c);r+=1
    sol=[0]*n
    for i,c in enumerate(piv):sol[c]=M[i][n]
    return sol
def bw(pts,deg,e):
    A=[];b=[]
    for X,y in pts:
        A.append([pow(X,i,P) for i in range(deg+e+1)]+[-y*pow(X,i,P)%P for i in range(e)]);b.append(y*pow(X,e,P)%P)
    s=solve(A,b);Q=s[:deg+e+1];E=s[deg+e+1:]+[1]
    q=[0]*(deg+1);R=Q[:]
    for i in range(deg,-1,-1):
        q[i]=R[i+e]
        for k in range(e+1):R[i+k]=(R[i+k]-q[i]*E[k])%P
    assert not any(R);return q
rows=[r for r in x['rows'] if r['unordered_pair']]
ev=lambda c,X:sum(v*pow(X,i,P) for i,v in enumerate(c))%P
s=bw([(r['x'],sum(r['unordered_pair'])%P) for r in rows],7,9)
p=bw([(r['x'],r['unordered_pair'][0]*r['unordered_pair'][1]%P) for r in rows],14,9)
D=[0]*15
for i in range(8):
    for j in range(8):D[i+j]+=s[i]*s[j]
D=[(D[i]-4*p[i])%P for i in range(15)]
# polynomial square root
d=max(i for i in range(15) if D[i]);assert d%2==0;h=d//2
lead=next(a for a in range(P) if a*a%P==D[d]);r=[0]*8;r[h]=lead;inv=pow(2*lead,-1,P)
for k in range(h-1,-1,-1):
    cur=sum(r[i]*r[h+k-i] for i in range(k+1,h) if 0<=h+k-i<8)
    r[k]=(D[h+k]-cur)*inv%P
half=pow(2,-1,P)
f=[(a+b)*half%P for a,b in zip(s,r)];g=[(a-b)*half%P for a,b in zip(s,r)]
bad=sorted(row['x'] for row in rows if sorted(row['unordered_pair'])!=sorted([ev(f,row['x']),ev(g,row['x'])]))
print(len(bad),f,g)
lo,hi=sorted([f,g]);J=lambda l:','.join(map(str,l))
a=f'{J(lo)}|{J(hi)}|{J(bad)}'
# viterbi
y=data(2,1);T=y['transition_cost'];E=y['emission_cost'];O=y['observations'];N=len(y['states'])
start=y['start'] if isinstance(y['start'],int) else y['states'].index(y['start'])
term=y['terminal'] if isinstance(y['terminal'],int) else y['states'].index(y['terminal'])
C=[[0 if j==term else 10**9 for j in range(N)]]
for t in range(len(O)-1,0,-1):
    C.insert(0,[min(T[i][j]+E[j][O[t]]+C[0][j] for j in range(N)) for i in range(N)])
cur=start;path='';tot=0
for t,o in enumerate(O):
    v,j=min((T[cur][j]+E[j][o]+C[t][j],j) for j in range(N))
    if t==0:tot=v
    cur=j;path+=y['states'][j]
answer(2,[a,f'{tot}|{path}'])
