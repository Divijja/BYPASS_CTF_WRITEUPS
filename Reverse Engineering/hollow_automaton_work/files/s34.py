def align(D,spec):
    o=D['alignment.json'];a,b=o['first'],o['second'];S_=o['substitution'];dl=o['deletion'];ins=o['insertion']
    n,m=len(a),len(b);f={(n,m):(0,'')}
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            c=[]
            if i<n:v=f[i+1,j];c.append((v[0]+dl[a[i]],'D'+v[1]))
            if j<m:v=f[i,j+1];c.append((v[0]+ins[b[j]],'I'+v[1]))
            if i<n and j<m:v=f[i+1,j+1];c.append((v[0]+S_[a[i]][b[j]],'M'+v[1]))
            if c:f[i,j]=min(c)
    return '%d|%s'%f[0,0]
SOLVERS['Sequence Alignment']=align
def oracle(D,spec):
    cal=D['calibration.json'];pg=D['program.json']
    T=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in cal['compound_traces']]
    T.sort(key=lambda t:len(t[1]))
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    ops=sorted({i[0] for t in T for i in t[1]}|{i[0] for i in pg['instructions']});assert len(ops)==7
    def run(s,prog,m,inv=False):
        for op,a,b in (reversed(prog) if inv else prog):
            k=m[op]
            if k=='XOR':s[a]^=b
            elif k=='ADD':s[a]=(s[a]+(-b if inv else b))&255
            elif k=='ROL':
                n=(-b if inv else b)%8;s[a]=((s[a]<<n)|(s[a]>>(8-n)))&255
            elif k=='SWAP':s[a],s[b%20]=s[b%20],s[a]
            elif k=='MIX':s[a]=(s[a]+(-s[b%20] if inv else s[b%20]))&255
            elif k=='MUL':s[a]=(s[a]*(pow(b|1,-1,256) if inv else b|1))&255
            else:s[a]^=s[b%20]
        return s
    regop={'SWAP','MIX','XORMIX'}
    for p in itertools.permutations(names):
        m=dict(zip(ops,p))
        out=[];ok=True
        for bef,ins_,aft in T:
            if any(m[op] in regop and (b>=20 or a==b) for op,a,b in ins_):ok=False;break
            s=run(bef[:],ins_,m)
            if sorted(s)!=sorted(aft):ok=False;break
            out.append((s,aft))
        if not ok:continue
        cand=[[i for i in range(20) if all(s[i]==e[k] for s,e in out)] for k in range(20)]
        if not all(len(c)==1 for c in cand):continue
        perm=[c[0] for c in cand];term=pg.get('exported_terminal') or pg.get('terminal_export') or pg.get('terminal')
        if term is None:raise Exception(str(pg.keys()))
        term=list(bytes.fromhex(term)) if isinstance(term,str) else term
        s=[0]*20
        for k,i in enumerate(perm):s[i]=term[k]
        s=run(s,pg['instructions'],m,True)
        return bytes(s).hex()+'|'+','.join(map(str,perm))+'|'+','.join('%d:%s'%(k,m[k]) for k in ops)
    raise Exception('oracle')
SOLVERS['Clockwork Oracle: Scrambled Register Bus']=oracle
