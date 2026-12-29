def numbered(D,spec):
    o=D['observations.json'];p=o['p'];m={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(m[a,b],y) for a,b,y in o['shares']]
    return ','.join(map(str,bw(pts,p,11,9)))
SOLVERS['Numbered Shares']=numbered
def packed(D,spec):
    fx=D['assembler-fixtures.json']['fixtures'];T=D['compound-traces.json']
    best=None
    for perm in itertools.permutations(range(3)):
        c=[collections.Counter(f['logical'][perm[j]]^bytes.fromhex(f['packed'])[j] for f in fx).most_common(1)[0] for j in range(3)]
        sc=sum(n for v,n in c)
        if best is None or sc>best[0]:best=(sc,perm,[v for v,n in c])
    _,perm,mask=best
    def dec(b):
        out=[]
        for i in range(0,len(b),3):
            l=[0]*3
            for j in range(3):l[perm[j]]=b[i+j]^mask[j]
            out.append(l)
        return out
    R_=T['registers']
    tr=sorted([(list(bytes.fromhex(t['before'])),dec(bytes.fromhex(t['packed_stream'])),list(bytes.fromhex(t['exported_after']))) for t in T['traces']],key=lambda t:len(t[1]))
    prog=dec(base64.b64decode(D['program.bin']['base64']))
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    ops=sorted({i[0] for t in tr for i in t[1]}|{i[0] for i in prog});assert len(ops)==7,ops
    def run(s,pr,m,inv=False):
        for op,a,b in (reversed(pr) if inv else pr):
            k=m[op]
            if k=='XOR':s[a]^=b
            elif k=='ADD':s[a]=(s[a]+(-b if inv else b))&255
            elif k=='ROL':
                n=(-b if inv else b)%8;s[a]=((s[a]<<n)|(s[a]>>(8-n)))&255
            elif k=='SWAP':s[a],s[b]=s[b],s[a]
            elif k=='MIX':
                assert a!=b;s[a]=(s[a]+(-s[b] if inv else s[b]))&255
            elif k=='MUL':s[a]=(s[a]*(pow(b|1,-1,256) if inv else b|1))&255
            else:
                assert a!=b;s[a]^=s[b]
        return s
    for p in itertools.permutations(names):
        m=dict(zip(ops,p));out=[];ok=True
        for bef,ins_,aft in tr:
            try:s=run(bef[:],ins_,m)
            except (IndexError,AssertionError):ok=False;break
            if sorted(s)!=sorted(aft):ok=False;break
            out.append((s,aft))
        if not ok:continue
        cand=[[i for i in range(R_) if all(s[i]==e[k] for s,e in out)] for k in range(R_)]
        if not all(len(c)==1 for c in cand):continue
        ex=[c[0] for c in cand];term=bytes.fromhex(D['terminal.json']['exported'])
        s=[0]*R_
        for k,i in enumerate(ex):s[i]=term[k]
        s=run(s,prog,m,True)
        j=lambda l:','.join(map(str,l))
        return bytes(s).hex()+'|'+j(perm)+'|'+j(mask)+'|'+j(ex)+'|'+','.join('%d:%s'%(k,m[k]) for k in ops)
    raise Exception('packed')
SOLVERS['Packed Oracle']=packed
