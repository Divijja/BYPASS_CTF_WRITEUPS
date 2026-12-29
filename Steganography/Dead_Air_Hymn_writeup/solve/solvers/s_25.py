import ast,itertools
from fractions import Fraction as Fr
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def clocks(j):
    d=j['observations'][0]['json'];ch={}
    for c,t,y in L(d['tie_points']): ch.setdefault(c,[]).append((t,y))
    fit={}
    for k,pts in ch.items():
        best=(0,None)
        for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(pts,3):
            if len({x1,x2,x3})<3: continue
            a=(Fr(y3-y2,x3-x2)-Fr(y2-y1,x2-x1))/(x3-x1)
            b=Fr(y2-y1,x2-x1)-a*(x1+x2);c=y1-a*x1*x1-b*x1
            if a<=0 or a.denominator!=1 or b.denominator!=1 or c.denominator!=1: continue
            a,b,c=int(a),int(b),int(c);n=sum(a*x*x+b*x+c==y for x,y in pts)
            if n>best[0]: best=(n,(a,b,c))
            if n>len(pts)//2: break
        fit[k]=best[1]
    out=[]
    for k,y in L(d['targets']):
        a,b,c=fit[k];r=[t for t in range(100000) if a*t*t+b*t+c==y];assert len(r)==1,(k,r,a,b,c);out.append(r[0])
    return ','.join(map(str,out))
def bus(j):
    d=j['observations'][0]['json'];pr=L(d['probes']);src=[]
    for o in range(32):
        b=max((sum(((x>>i)^m)&1==(y>>o&1) for x,y in pr),i,m) for i in range(32) for m in (0,1));src.append(b[1:])
    assert len({i for i,m in src})==32
    out=b''
    for y in L(d['target']):
        x=0
        for o,(i,m) in enumerate(src): x|=((y>>o&1)^m)<<i
        out+=x.to_bytes(4,'little')
    return out.decode()
SOLVERS={'Drifted Public Clocks':clocks,'Rotated Bit Bus':bus}
