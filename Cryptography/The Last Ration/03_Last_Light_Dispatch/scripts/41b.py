import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
from math import comb
A,B=load(41);e=A['observations'][0]['json'];p=e['p'];Pr=e['probes']
(s0,i0,t0),(s1,i1,t1)=Pr[0],Pr[1];w,N=solve([[s0,i0],[s1,i1]],[t0,t1],p);a,b=w
assert all((a*s+b*i)%p==t for s,i,t in Pr)
S=e['terminal']
for x in reversed(e['inputs']):S=(S-b*x)*pow(a,-1,p)%p
a1=str(S);print(hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
e=B['observations'][0]['json'];n=e['size']
def opts(c):
    r=c['runs'];nn=[i for i,v in enumerate(r) if v is None];rem=c['total']-sum(v for v in r if v)
    if not nn:return [r]
    o=[]
    def rec(k,left,cur):
        if k==len(nn)-1:
            if left>=1:cur=cur+[left];rr=r[:]
            else:return
            for i,v in zip(nn,cur):rr[i]=v
            o.append(rr);return
        for v in range(1,left):rec(k+1,left-v,cur+[v])
    rec(0,rem,[]);return o
def place(runs):
    out=[]
    def rec(i,pos,m):
        if i==len(runs):out.append(m);return
        need=sum(runs[i:])+len(runs)-i-1
        for s in range(pos,n-need+1):
            rec(i+1,s+runs[i]+1,m|(((1<<runs[i])-1)<<s))
    rec(0,0,0);return out
def lineset(c):
    s=set()
    for r in opts(c):s.update(place(r))
    return list(s)
Rw=[lineset(c) for c in e['rows']];Cl=[lineset(c) for c in e['columns']];print(max(map(len,Rw)),max(map(len,Cl)))
FULL=(1<<n)-1
def propagate(Rw,Cl):
    ch=True
    while ch:
        ch=False
        for it in range(2):
            L,O=(Rw,Cl) if it==0 else (Cl,Rw)
            for i in range(n):
                if not L[i]:return False
                on=FULL;off=FULL
                for m in L[i]:on&=m;off&=~m
                for j in range(n):
                    if on>>j&1:
                        k=len(O[j]);O[j]=[m for m in O[j] if m>>i&1]
                        if len(O[j])!=k:ch=True
                    elif off>>j&1:
                        k=len(O[j]);O[j]=[m for m in O[j] if not m>>i&1]
                        if len(O[j])!=k:ch=True
    return True
sols=[]
def check(Rw):
    g=[Rw[i][0] for i in range(n)];h=n//2
    q=[sum(bin(g[i]&((1<<h)-1)).count('1') for i in range(h)),sum(bin(g[i]>>h).count('1') for i in range(h)),sum(bin(g[i]&((1<<h)-1)).count('1') for i in range(h,n)),sum(bin(g[i]>>h).count('1') for i in range(h,n))]
    d=[sum(g[i]>>i&1 for i in range(n)),sum(g[i]>>(n-1-i)&1 for i in range(n))]
    return q==e['quadrants'] and d==e['diagonals']
def solve_(Rw,Cl):
    if len(sols)>2:return
    Rw=[l[:] for l in Rw];Cl=[l[:] for l in Cl]
    if not propagate(Rw,Cl):return
    if all(len(l)==1 for l in Rw):
        if check(Rw):sols.append([l[0] for l in Rw])
        return
    i=min((k for k in range(n) if len(Rw[k])>1),key=lambda k:len(Rw[k]))
    for m in Rw[i]:
        R2=Rw[:];R2[i]=[m];solve_(R2,Cl)
solve_(Rw,Cl);print(len(sols))
g=sols[0];a2=''.join(str(g[i]>>j&1) for i in range(n) for j in range(n));fin(41,a1,a2)
