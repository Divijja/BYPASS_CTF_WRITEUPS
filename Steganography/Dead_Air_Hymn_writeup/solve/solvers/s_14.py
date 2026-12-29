import ast
from gf import *
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def split(j):
    d=j['observations'][0]['json'];p=int(d['p']);pts=L(d['observations']);e=5;k=9
    A=[];b=[]
    # monic degree 9 f: f(x)E(x)=y E(x)
    for x,y in pts:
        A.append([pow(x,i,p) for i in range(k+e)]+[-y*pow(x,i,p) for i in range(e)]);b.append(y*pow(x,e,p)-pow(x,k+e,p))
    s=solve_mod(A,b,p);Q=s[:k+e]+[1];E=s[k+e:]+[1]
    f,r=pdivmod(Q,E,p);assert not r
    roots=[x for x in range(p) if pev(f,x,p)==0]
    if len(roots)!=9:  # fall back: y-values are f(x)
        raise Exception((len(roots),f))
    return ','.join(map(str,roots))
def scan(j):
    d=j['observations'][0]['json'];w=int(d['width']);al=d['alphabet'];out=''
    for a,b,c in L(d['scans']):
        h=[s for s in range(1,len(al)+1) if sum(a[i]!=b[(i-s)%w] for i in range(w))==15]
        assert len(h)==1;out+=al[h[0]-1]
    return out
SOLVERS={'Split Codeword':split,'Shifted Scanlines':scan}
