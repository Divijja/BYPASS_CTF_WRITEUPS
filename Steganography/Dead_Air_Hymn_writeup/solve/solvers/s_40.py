import ast,random,hashlib
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def overlap(j):
    d=j['observations'][0]['json']
    for sign in (1,-1):
        src={};ok=True
        for st,rot,fr in L(d['records']):
            n=len(fr)
            for i in range(n):
                v=fr[(i-sign*rot)%n];k=(st+i)%101
                if src.setdefault(k,v)!=v: ok=False
        if ok: return ','.join(str(src[i]) for i in L(d['indices']))
    raise Exception('fail')
def lattice(j):
    d=j['observations'][0]['json'];w=int(d['width']);tr=L(d['traces']);F=int(d['max_faults_per_output_bit']);rng=random.Random(1)
    X=[x|1<<w for x,_ in tr];sols=[]
    for o in range(w):
        Y=[y>>o&1 for _,y in tr]
        for it in range(100000):
            piv={}
            for i in rng.sample(range(len(tr)),len(tr)):
                v=X[i];y=Y[i]
                while v:
                    h=v.bit_length()-1
                    if h in piv: v^=piv[h][0];y^=piv[h][1]
                    else: piv[h]=(v,y);break
                if len(piv)==w+1: break
            c=0
            for h in range(w+1):
                v,y=piv[h]
                if y^(bin((v^(1<<h))&c).count('1')&1): c|=1<<h
            if sum((bin(x&c).count('1')&1)!=y for x,y in zip(X,Y))<=F: break
        else: raise Exception('fail')
        sols.append(c)
    out=[]
    for y in L(d['capture']):
        x=solve_mod([[c>>i&1 for i in range(w)] for c in sols],[(y>>o&1)^(sols[o]>>w&1) for o in range(w)],2)
        out.append('%05x'%sum(b<<i for i,b in enumerate(x)))
    return ','.join(out)
SOLVERS={'Overlapping Export':overlap,'Binary Lattice':lattice}
