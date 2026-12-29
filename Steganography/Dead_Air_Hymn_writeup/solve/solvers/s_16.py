import ast,itertools
from fractions import Fraction as F
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def persp(j):
    d=j['observations'][0]['json'];P=2**61-1
    m=lambda s:(F(s).numerator*pow(F(s).denominator,-1,P))%P
    c=[(x,y,m(u),m(v)) for x,y,u,v in L(d['control'])]
    def app(h,x,y):
        den=(h[6]*x+h[7]*y+101)%P
        if not den: return None
        iv=pow(den,-1,P);return ((h[0]*x+h[1]*y+h[2])*iv%P,(h[3]*x+h[4]*y+h[5])*iv%P)
    for q in itertools.combinations(c,4):
        A=[];b=[]
        for x,y,u,v in q:
            A.append([x,y,1,0,0,0,-u*x,-u*y]);b.append(101*u)
            A.append([0,0,0,x,y,1,-v*x,-v*y]);b.append(101*v)
        h=solve_mod(A,b,P)
        if h and sum(app(h,x,y)!=(u,v) for x,y,u,v in c)<=5: break
    t=tuple(m(s) for s in L(d['photograph']))
    r=[(x,y) for x in range(1,12) for y in range(1,12) if app(h,x,y)==t]
    assert len(r)==1;return '%d,%d'%r[0]
def syntax(j):
    d=j['observations'][0]['json'];sym=L(d['symbols']);t=L(d['terminals']);lc=L(d['leaf_costs']);rl=L(d['rules']);n=len(t)
    T={}
    for i in range(n):
        T[i,i+1]={s:(lc[s][t[i]],f'{s}({t[i]})') for s in sym if lc[s][t[i]] is not None}
    for ln in range(2,n+1):
        for i in range(n-ln+1):
            c={}
            for k in range(i+1,i+ln):
                for p,a,b,w in rl:
                    if a in T[i,k] and b in T[k,i+ln]:
                        x=T[i,k][a];y=T[k,i+ln][b];v=(x[0]+y[0]+w,f'{p}({x[1]},{y[1]})')
                        if p not in c or v<c[p]: c[p]=v
            T[i,i+ln]=c
    v=T[0,n][d['root']]
    return f'{v[0]}|{v[1]}'
SOLVERS={'Perspective Survey':persp,'Weighted Syntax':syntax}
