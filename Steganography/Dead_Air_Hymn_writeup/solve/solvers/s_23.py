import ast,random,zlib,itertools
from collections import Counter
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def mesh(j):
    d=j['observations'][0]['json'];p=int(d['modulus']);nodes=L(d['nodes']);an,av=L(d['anchor']);rd=L(d['readings']);f=int(d['faults'])
    nb={n:[] for n in nodes}
    for r in rd:
        nb[r['b']].append((r['a'],r['delta']));nb[r['a']].append((r['b'],-r['delta']%p))
    rng=random.Random(1)
    for trial in range(2000):
        ph={an:av}
        if trial:
            o=rng.choice(nb[an]);ph[o[0]]=(av-o[1])%p
        for it in range(60):
            ch=False
            for n in rng.sample(nodes,len(nodes)):
                if n==an: continue
                c=Counter((ph[m]+dl)%p for m,dl in nb[n] if m in ph)
                if not c: continue
                v=c.most_common(1)[0][0]
                if ph.get(n)!=v: ph[n]=v;ch=True
            if not ch: break
        bad=[r['id'] for r in rd if (ph[r['b']]-ph[r['a']])%p!=r['delta']]
        if len(bad)==f: break
    else: raise Exception('fail')
    return ','.join(str(ph[n]) for n in nodes)+'|'+','.join(sorted(bad))
def nonlin(j):
    d=j['observations'][0]['json'];ex=L(d['examples'])
    mons=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<k) for i,k in itertools.combinations(range(8),2)]
    feat=lambda x:sum(1<<t for t,m in enumerate(mons) if x&m==m)
    F=[feat(x) for x,_ in ex];rng=random.Random(1);perm=[0]*256
    for bit in range(8):
        Y=[y>>bit&1 for _,y in ex];best=(10**9,None)
        stall=0
        for trial in range(20000):
            piv={}
            for i in rng.sample(range(len(ex)),len(ex)):
                v=F[i];y=Y[i]
                while v:
                    h=v.bit_length()-1
                    if h in piv: v^=piv[h][0];y^=piv[h][1]
                    else: piv[h]=(v,y);break
                if len(piv)==37: break
            assert len(piv)==37
            c=0
            for h in range(37):
                v,y=piv[h]
                if y^(bin((v^(1<<h))&c).count('1')&1): c|=1<<h
            err=sum((bin(F[i]&c).count('1')&1)!=Y[i] for i in range(len(ex)))
            if err<best[0]: best=(err,c);stall=0
            else: stall+=1
            if stall>1500: break
        for x in range(256): perm[x]|=(bin(feat(x)&best[1]).count('1')&1)<<bit
        print('bit',bit,'errors',best[0],len(ex))
    assert len(set(perm))==256
    inv={v:i for i,v in enumerate(perm)}
    msg=''.join(chr(inv[c]) for c in L(d['ciphertext']))
    assert zlib.crc32(msg.encode())==int(d['crc32'])
    return msg+'|'+bytes(perm).hex()
SOLVERS={'Phase Mesh':mesh,'Nonlinear Parity':nonlin}
