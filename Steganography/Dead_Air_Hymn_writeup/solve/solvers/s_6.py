import ast,base64,hashlib,itertools
from gf import *
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def mirrors(j):
    d=j['observations'][0]['json'];m=j['observations'][1]['json']
    rt=L(d['register_tests']);lo,hi=L(d['prime_interval'])
    ps=[p for p in range(lo,hi+1) if all(p%q for q in range(2,int(p**.5)+1)) and sum((a*b+c)%p!=r for a,b,c,r in rt)==int(d['register_faults'])]
    assert len(ps)==1;p=ps[0]
    tc=L(d['tag_calibration']);tf=int(d['tag_faults'])
    for (x1,t1),(x2,t2) in itertools.combinations(tc,2):
        if (x1-x2)%p==0: continue
        g=(t1-t2)*pow(x1-x2,-1,p)%p;b=(t1-g*x1)%p
        if sum((g*x+b)%p!=t for x,t in tc)==tf and g: break
    else: raise Exception('tag')
    rows=L(m['rows']);n=int(m['degree']);e=int(m['corrupted_pairs'])
    xs=[(r['tag']-b)*pow(g,-1,p)%p for r in rows]
    S=bw([(x,sum(r['pair'])%p) for x,r in zip(xs,rows)],n+1,e,p)
    R=bw([(x,r['pair'][0]*r['pair'][1]%p) for x,r in zip(xs,rows)],2*n+1,e,p)
    S2=[0]*(2*n+1)
    for i in range(n+1):
        for k in range(n+1): S2[i+k]+=S[i]*S[k]
    D=psqrt([(S2[i]-4*R[i])%p for i in range(2*n+1)],n,p)
    h=(p+1)//2
    P=[(s+d_)*h%p for s,d_ in zip(S,D)];Q=[(s-d_)*h%p for s,d_ in zip(S,D)]
    bad=sorted(x for x,r in zip(xs,rows) if sorted((pev(P,x,p),pev(Q,x,p)))!=sorted(v%p for v in r['pair']))
    assert len(bad)==e
    a,bb=sorted([P,Q])
    c=lambda v:','.join(map(str,v))
    return f"{p},{g},{b}|{c(a)}|{c(bb)}|{c(bad)}"
def lanes(j):
    o={x['name']:x for x in j['observations']};d=o['card.json']['json']
    cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in L(d['calibration'])];f=int(d['faults'])
    pm=[]
    for jj in range(8):
        c=[]
        for i in range(8):
            from collections import Counter
            m,n=Counter(a[i]^b[jj] for a,b in cal).most_common(1)[0]
            if n>=len(cal)-f: c.append((n,i,m))
        c.sort(reverse=True);pm.append(c[0][1:])
    assert sorted(i for i,m in pm)==list(range(8))
    ln=[base64.b64decode(o[f'lanes/{k}.bin']['base64']) for k in range(8)]
    out=bytearray()
    for r in range(len(ln[0])):
        w=[0]*8
        for jj,(i,m) in enumerate(pm): w[i]=ln[jj][r]^m
        out+=bytes(w)
    out=bytes(out[:int(d['size'])])
    assert hashlib.sha256(out).hexdigest()==d['archive_sha256']
    return out[256:304].decode()
SOLVERS={'Field of Mirrors':mirrors,'Lane Permutation':lanes}
