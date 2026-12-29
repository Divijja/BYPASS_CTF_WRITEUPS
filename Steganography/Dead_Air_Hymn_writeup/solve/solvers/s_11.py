import ast,zlib
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def parities(j):
    d=j['observations'][0]['json'];w=int(d['width']);N=w*w
    A=[];b=[]
    for k,v in L(d['known']).items():
        A.append([int(i==int(k)) for i in range(N)]);b.append(v)
    for p in L(d['parities']):
        r=[0]*N
        for c in p['cells']: r[c%N] ^=1; assert c<N
        A.append(r);b.append(p['parity'])
    s=solve_mod(A,b,2);out=''.join(map(str,s))
    assert zlib.crc32(out.encode())==int(d['checksum'])
    return out
def mixed(j):
    d=j['observations'][0]['json'];B=L(d['bases'])
    def dig(n):
        o=[]
        for b in B: o.append(n%b);n//=b
        return o
    pr=L(d['probes']);D=[dig(n) for n,_ in pr];t=L(d['target']);o=[None]*len(B)
    for k in range(len(B)):
        c=[i for i in range(len(B)) if all(D[m][i]==pr[m][1][k] for m in range(len(pr)))]
        assert len(c)==1;o[c[0]]=t[k]
    n=0;m=1
    for v,b in zip(o,B): n+=v*m;m*=b
    return str(n)
SOLVERS={'Unwritten Parities':parities,'Mixed Radix':mixed}
