def gf2(rows,n):
    # rows: ints, bit n = rhs
    piv={}
    for r in rows:
        for c,p in piv.items():
            if r>>c&1:r^=p
        low=r&((1<<n)-1)
        if not low:
            if r>>n&1:return None
            continue
        c=low.bit_length()-1
        for k in piv:
            if piv[k]>>c&1:piv[k]^=r
        piv[c]=r
    return [piv[c]>>n&1 if c in piv else 0 for c in range(n)],len(piv)
def parities(D,spec):
    d=D['parity-card.json'];w=d['width'];N=w*w
    rows=[sum(1<<c for c in p['cells'])|(p['parity']<<N) for p in d['parities']]
    rows+=[(1<<int(k))|(v<<N) for k,v in d['known'].items()]
    x,rank=gf2(rows,N);assert rank==N,rank
    s=''.join(map(str,x));assert zlib.crc32(s.encode())==d['checksum'];return s
SOLVERS['Unwritten Parities']=parities
def triangular(D,spec):
    o=D['observations.json'];W=o['width'];fs=[]
    for i in range(W):
        pairs=list(itertools.combinations(range(i),2)) if i>=2 else [None]
        found=[]
        for pr in pairs:
            rows=[]
            for a,b in o['probes']:
                v=((a^b)>>i)&1
                if pr:v^=(a>>pr[0])&(a>>pr[1])&1
                rows.append((a&((1<<i)-1))|(1<<i)|(v<<(i+1)))
            r=gf2(rows,i+1)
            if r:found.append((pr,r[0]))
        assert len(found)==1,(i,len(found));fs.append(found[0])
    out=b''
    for t in o['target']:
        x=0
        for i,(pr,c) in enumerate(fs):
            v=(t>>i)&1^c[i]
            for j in range(i):v^=c[j]&(x>>j)&1
            if pr:v^=(x>>pr[0])&(x>>pr[1])&1
            x|=v<<i
        out+=x.to_bytes(3,'little')
    a=out.rstrip(b'\0').decode()
    for c in (a,out[:-1].decode()):
        if H(c)==o['answer_sha256']:return c
    raise Exception('tri '+a)
SOLVERS['Triangular Function']=triangular
