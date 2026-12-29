def placement(D,spec):
    o=D['placement.json'];n=11;C=np.array([[10**9 if v is None else v for v in r] for r in o['placement']],dtype=np.int64)
    Di=np.array(o['distance'],dtype=np.int64);W=np.array(o['interaction'],dtype=np.int64)
    rest=np.array(list(itertools.permutations(range(9))),dtype=np.int8);best=None;cnt=0
    for a,b in itertools.permutations(range(n),2):
        others=np.array([s for s in range(n) if s not in(a,b)]);P=[np.full(len(rest),a),np.full(len(rest),b)]+[others[rest[:,i]] for i in range(9)]
        tot=sum(C[i][P[i]] for i in range(n))
        for i in range(n):
            for j in range(i+1,n):
                if W[i,j]:tot=tot+W[i,j]*Di[P[i],P[j]]
        m=int(tot.min())
        if best is None or m<best:best=m;idx=int(np.argmin(tot));arg=[int(q[idx]) for q in P];cnt=int((tot==m).sum())
        elif m==best:cnt+=1
    assert cnt==1
    return ','.join(map(str,arg))+'|%d'%best
SOLVERS['Coupled Placement']=placement
def bw(pts,p,k,e):
    rows=[[pow(x,i,p) for i in range(k+e+1)]+[-y*pow(x,i,p)%p for i in range(e)]+[y*pow(x,e,p)%p] for x,y in pts]
    s=gauss_any(rows,p,k+2*e+1);Q=s[:k+e+1];E=s[k+e+1:]+[1]
    f,r=pdiv(Q,E,p);assert not r
    while len(f)>k+1:assert f.pop()==0
    return f
def choirs(D,spec):
    o=D['paired-shares.json'];p=o['modulus'];d=o['degree_each'];rows=[r for r in o['rows'] if r['unordered_pair']];e=o['bad_pairs']
    S=bw([(r['x'],sum(r['unordered_pair'])%p) for r in rows],p,d,e)
    Pr=bw([(r['x'],r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in rows],p,2*d,e)
    S2=[0]*(2*d+1)
    for i in range(d+1):
        for j in range(d+1):S2[i+j]=(S2[i+j]+S[i]*S[j])%p
    Dq=[(a-4*b)%p for a,b in zip(S2,Pr)]
    lead=next(v for v in range(1,p) if v*v%p==Dq[2*d])
    R_=[0]*(d+1);R_[d]=lead;iv=pow(2*lead,-1,p)
    for i in range(d-1,-1,-1):
        k=d+i
        s=sum(R_[a]*R_[k-a] for a in range(i+1,d) if 0<=k-a<=d)
        R_[i]=(Dq[k]-s)*iv%p
    sq=[0]*(2*d+1)
    for i in range(d+1):
        for j in range(d+1):sq[i+j]=(sq[i+j]+R_[i]*R_[j])%p
    assert sq==Dq
    h=pow(2,-1,p)
    A=[(s+r)*h%p for s,r in zip(S,R_)];B=[(s-r)*h%p for s,r in zip(S,R_)]
    A,B=sorted([A,B])
    ev=lambda c,x:sum(v*pow(x,i,p) for i,v in enumerate(c))%p
    bad=sorted(r['x'] for r in rows if sorted(r['unordered_pair'])!=sorted([ev(A,r['x']),ev(B,r['x'])]))
    assert len(bad)==e
    j=lambda l:','.join(map(str,l))
    return j(A)+'|'+j(B)+'|'+j(bad)
SOLVERS['Parity Cathedral: Twin Choirs']=choirs
