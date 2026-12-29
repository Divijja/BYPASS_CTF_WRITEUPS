from chain import *; from util import *
import zlib,struct
A,B=load(21)['cryptograms']
o=obs(A);c=o['calibration.json'];cap=o['capture.json'];p=c['modulus'];L=c['channel_labels']
perm=[]
for s in range(6):
    sc=[sum(x['exported'][s]==x['canonical'][j] for x in L) for j in range(6)];perm.append(sc.index(max(sc)));assert max(sc)>=len(L)-3
def un(e):
    r=[0]*6
    for s,i in enumerate(perm): r[i]=e[s]
    return r
S=c['samples'];rows=[t['stimulus']+[1] for t in S];M=[]
for j in range(6):
    v=[un(t['exported'])[j] for t in S]
    while True:
        I=random.sample(range(36),7);x=solve([rows[i] for i in I],[v[i] for i in I],p)
        if x and sum((sum(a*b for a,b in zip(r,x))-t)%p!=0 for r,t in zip(rows,v))<=9: break
    M.append(x)
bad=sorted(t['id'] for t,r in zip(S,rows) if [sum(a*b for a,b in zip(r,m))%p for m in M]!=un(t['exported']))
prev=cap['initial_feedback'];pt=''
for blk in cap['blocks']:
    y=un(blk);u=solve([m[:6] for m in M],[y[j]-M[j][6] for j in range(6)],p)
    pt+=''.join(cap['alphabet'][(u[i]-prev[i])%p] for i in range(6));prev=y
print(len(bad),pt)
m=next((pt[:n] for n in range(len(pt),0,-1) if zlib.crc32(pt[:n].encode())==cap['crc32']),None);print(m)
a1=m+'|'+','.join(bad)
o=obs(B)['observations.json'];N=65536;P=o['probes']
def inv_mat(M):
    n=len(M);A=[list(r)+[int(i==j) for j in range(n)] for i,r in enumerate(M)]
    for c_ in range(n):
        k=next((i for i in range(c_,n) if A[i][c_]&1),None)
        if k is None: return None
        A[c_],A[k]=A[k],A[c_];iv=pow(A[c_][c_],-1,N);A[c_]=[v*iv%N for v in A[c_]]
        for i in range(n):
            if i!=c_ and A[i][c_]:
                f=A[i][c_];A[i]=[(a-f*b)%N for a,b in zip(A[i],A[c_])]
    return [r[n:] for r in A]
while True:
    I=random.sample(P,7);R=inv_mat([x+[1] for x,y in I])
    if not R: continue
    W=[[sum(R[i][k]*I[k][1][j] for k in range(7))%N for i in range(7)] for j in range(6)]
    if sum([sum(a*b for a,b in zip(W[j],x+[1]))%N for j in range(6)]!=y for x,y in P)<=4: break
R=inv_mat([w[:6] for w in W]);out=b''
for t in o['target']:
    d=[t[j]-W[j][6] for j in range(6)]
    out+=struct.pack('>6H',*[sum(R[i][j]*d[j] for j in range(6))%N for i in range(6)])
a2=out.rstrip(b'\0').decode();print(a2,sha(a2)==o['answer_sha256'])
submit(21,[a1,a2])
