from gf import *
def shares(j):
    d=j['observations'][0]['json'];p=d['p']
    tab={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(tab[(a,b)],c) for a,b,c in d['shares']]
    k=12
    e=(len(pts)-k)//2;e=min(e,9)
    A=[];b=[]
    for x,y in pts:
        A.append([pow(x,i,p) for i in range(k+e)]+[-y*pow(x,i,p) for i in range(e)]);b.append(y*pow(x,e,p))
    s=solve_mod(A,b,p);Q=s[:k+e];E=s[k+e:]+[1]
    f,r=pdivmod(Q,E,p);assert not r
    f=(f+[0]*k)[:k]
    assert sum(pev(f,x,p)!=y for x,y in pts)==9
    return ','.join(map(str,f))
def rational(j):
    d=j['observations'][0]['json'];p=d['prime'];n,m,e=d['numerator_degree'],d['denominator_degree'],d['faults']
    A=[];b=[]
    for x,y in d['rows']:
        A.append([pow(x,i,p) for i in range(n+e+1)]+[-y*pow(x,i,p) for i in range(m+e)]);b.append(y*pow(x,m+e,p))
    s=solve_mod(A,b,p);Q=s[:n+e+1];R=s[n+e+1:]+[1]
    E=pgcd(Q,R,p);N,r=pdivmod(Q,E,p);assert not r;D,r=pdivmod(R,E,p);assert not r
    N=(N+[0]*(n+1))[:n+1];D=(D+[0]*(m+1))[:m+1]
    bad=sorted(x for x,y in d['rows'] if pev(N,x,p)*pow(pev(D,x,p),-1,p)%p!=y)
    assert len(bad)==e
    return '|'.join(','.join(map(str,v)) for v in (N,D,bad))
SOLVERS={'Numbered Shares':shares,'Rational Refraction':rational}
