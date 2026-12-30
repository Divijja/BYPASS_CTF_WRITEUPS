from common import *
R=load(1)
# A: clocks
J=R[0]['observations'][0]['json'];cal=J['calibration'];ev=J['events']
devs=sorted({c['device'] for c in cal});par={}
for dv in devs:
    C=[(c['reference'],c['raw']) for c in cal if c['device']==dv]
    good=[(g,b,p) for g in J['gain_options'] for p in range(6,11) for b in range(-800,801) if sum(g*t+b+t//p!=r for t,r in C)<=5]
    assert len(good)==1,(dv,good);par[dv]=good[0]
T=[]
for e in ev:
    g,b,p=par[e['device']]
    t0=int((e['raw']-b)/(g+1/p))
    c=[t for t in range(t0-5,t0+6) if g*t+b+t//p==e['raw']];assert len(c)==1;T.append((c[0],e['id']))
a1=','.join(i for _,i in sorted(T))+'|'+';'.join(f'{d}:{par[d][0]},{par[d][1]},{par[d][2]}' for d in devs)
# B: Berlekamp-Welch
J=R[1]['observations'][0]['json'];p=J['p']
pos={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(pos[(a,b)],c) for a,b,c in J['shares'] if (a,b) in pos]
def solve(M,n,p):
    r=0;piv=[]
    for c in range(n):
        i=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if i is None: continue
        M[r],M[i]=M[i],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for j in range(len(M)):
            if j!=r and M[j][c]: f=M[j][c];M[j]=[(u-f*v)%p for u,v in zip(M[j],M[r])]
        piv.append(c);r+=1
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x
def bw(pts,k,e,p):
    M=[[pow(x,j,p) for j in range(k+e)]+[-y*pow(x,j,p)%p for j in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
    s=solve(M,k+2*e,p);Q=s[:k+e];E=s[k+e:]+[1];q=[0]*k
    for i in range(k-1,-1,-1):
        q[i]=Q[i+e]
        for j in range(e+1): Q[i+j]=(Q[i+j]-q[i]*E[j])%p
    return q if not any(v%p for v in Q) else None
for e in range(9,(len(pts)-12)//2+1):
    q=bw(pts,12,e,p)
    if q: break
a2=','.join(map(str,q))
print(len(pts),hashlib.sha256(a2.encode()).hexdigest()==J['answer_sha256'])
prev=a1+'\n'+a2
open('prev2.txt','w').write(prev)
