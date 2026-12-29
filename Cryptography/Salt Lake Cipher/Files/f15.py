from ac import *; from util import *; import random,struct
C=folio(15)['cryptograms']
d=C[0]['observations'][0]['json'];p=d['modulus'];T=d['traces'];k=d['order'];print('traces',len(T))
def run(c,seed,m):
    s=list(seed)
    for _ in range(m): s.append(sum(a*b for a,b in zip(c,s[::-1][:k]))%p)
    return s
while True:
    sm=random.sample(T,k)
    c=solve([t[:k][::-1] for t in sm],[t[k] for t in sm],p)
    if c is None: continue
    if all(sum(a!=b for a,b in zip(run(c,t[:k],len(t)-k),t))==1 for t in T): break
check(15,0,j(c)+'|'+j(run(c,d['terminal_seed'],d['forecast_count'])[k:]))
d=C[1]['observations'][0]['json'];m=65536;P=d['probes']
def solve2k(A,b):
    n=len(A[0]);M=[r+[v] for r,v in zip(A,b)]
    for col in range(n):
        piv=next((i for i in range(col,len(M)) if M[i][col]&1),None)
        if piv is None: return None
        M[col],M[piv]=M[piv],M[col];inv=pow(M[col][col],-1,m);M[col]=[a*inv%m for a in M[col]]
        for i in range(len(M)):
            if i!=col and M[i][col]: f=M[i][col];M[i]=[(a-f*bb)%m for a,bb in zip(M[i],M[col])]
    return [M[i][n] for i in range(n)]
rows=[x+[1] for x,y in P];rows_o=[]
for c in range(6):
    for it in range(100000):
        sm=random.sample(range(len(P)),7)
        v=solve2k([rows[i] for i in sm],[P[i][1][c] for i in sm])
        if v and sum(sum(a*b for a,b in zip(r,v))%m!=P[i][1][c] for i,r in enumerate(rows))<=4: break
    rows_o.append(v)
out=b''
for y in d['target']:
    x=solve2k([r[:6] for r in rows_o],[(a-r[6])%m for a,r in zip(y,rows_o)])
    out+=struct.pack('>6H',*x)
print(out);check(15,1,out.rstrip(b'\0').decode())
