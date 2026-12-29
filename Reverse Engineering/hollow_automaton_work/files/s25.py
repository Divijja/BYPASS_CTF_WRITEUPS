def carry(D,spec):
    o=D['observations.json'];p=o['p'];pr=o['probes']
    def ok(a,b,S,x,y):
        for u,v in zip(x,y):
            if (a*u+b+S)%p!=v:return False
            S=(3*S+5*u+v)%p
        return True
    x0,y0=pr[0]
    for a in range(1,p):
        for b in range(1,p):
            S=(y0[0]-a*x0[0]-b)%p
            if S and (a*x0[1]+b+3*S+5*x0[0]+y0[0]-y0[1])%p==0 and all(ok(a,b,S,x,y) for x,y in pr):
                out='';s=S;ia=pow(a,-1,p)
                for y in o['target']:
                    x=(y-b-s)*ia%p;out+=chr(x);s=(3*s+5*x+y)%p
                if H(out)==o['answer_sha256']:return out
    raise Exception('carry')
SOLVERS['Carry Cipher']=carry
def nonlin(D,spec):
    o=D['logic-samples.json'];ex=o['examples']
    mon=lambda x:[1]+[(x>>i)&1 for i in range(8)]+[((x>>i)&(x>>j))&1 for i,j in itertools.combinations(range(8),2)]
    F=[sum(v<<k for k,v in enumerate(mon(x))) for x in range(256)]
    par=lambda c:[bin(c&F[x]).count('1')&1 for x in range(256)]
    random.seed(5);table=[0]*256
    for bit in range(8):
        best=None
        for it in range(3000):
            r=gf2([F[x]|(((y>>bit)&1)<<37) for x,y in random.sample(ex,42)],37)
            if not r or r[1]<37:continue
            c=sum(v<<k for k,v in enumerate(r[0]));t=par(c)
            s=sum(t[x]==((y>>bit)&1) for x,y in ex)
            if best is None or s>best[0]:best=(s,t)
            if s>len(ex)*0.85:break
        for x in range(256):table[x]|=best[1][x]<<bit
    assert len(set(table))==256
    inv={v:i for i,v in enumerate(table)}
    msg=bytes(inv[c] for c in o['ciphertext']);assert zlib.crc32(msg)==int(o['crc32']),msg
    return msg.decode()+'|'+bytes(table).hex()
SOLVERS['Nonlinear Parity']=nonlin
