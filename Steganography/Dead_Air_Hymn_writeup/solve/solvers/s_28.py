import ast,base64,itertools
from collections import Counter
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def vm(j):
    o={x['name']:x['json'] if 'json' in x else x for x in j['observations']}
    fx=o['assembler-fixtures.json'];f=L(fx['fixtures']);nf=int(fx['faults'])
    src=[];mask=[]
    for jj in range(3):
        n,i,m=max((Counter(x['logical'][i]^bytes.fromhex(x['packed'])[jj] for x in f).most_common(1)[0][::-1]+(i,) for i in range(3)),default=None) if False else max((lambda c:(c[1],i,c[0]))(Counter(x['logical'][i]^bytes.fromhex(x['packed'])[jj] for x in f).most_common(1)[0]) for i in range(3))
        assert n>=len(f)-nf;src.append(i);mask.append(m)
    assert len(set(src))==3
    def unpack(b):
        out=[]
        for k in range(0,len(b),3):
            ins=[0,0,0]
            for jj in range(3): ins[src[jj]]=b[k+jj]^mask[jj]
            out.append(ins)
        return out
    tr=L(o['compound-traces.json']['traces'])
    T=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in tr]
    cnt=[Counter() for _ in range(16)]
    for b,_,e in T:
        for jj in range(16):
            for i in range(16):
                if b[i]==e[jj]: cnt[jj][i]+=1
    perm=[c.most_common(1)[0][0] for c in cnt];assert len(set(perm))==16,perm
    ops=sorted({i[0] for _,p,_ in T for i in p});assert len(ops)==7,ops
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def step(r,n,a,b):
        a&=15
        if n=='XOR': r[a]^=b
        elif n=='ADD': r[a]=(r[a]+b)&255
        elif n=='ROL':
            s=b%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif n=='SWAP': c=b&15;r[a],r[c]=r[c],r[a]
        elif n=='MIX': r[a]=(r[a]+r[b&15])&255
        elif n=='MUL': r[a]=r[a]*(b|1)&255
        else: r[a]^=r[b&15]
    sols=[]
    for p in itertools.permutations(names):
        m=dict(zip(ops,p))
        for b,pr,e in T:
            r=list(b)
            for op,a,c in pr: step(r,m[op],a,c)
            if any(r[perm[k]]!=e[k] for k in range(16)): break
        else: sols.append(m)
    assert len(sols)==1,len(sols)
    m=sols[0]
    term=bytes.fromhex(o['terminal.json']['exported']);r=[0]*16
    for k in range(16): r[perm[k]]=term[k]
    for op,a,b in reversed(unpack(base64.b64decode(o['program.bin']['base64']))):
        n=m[op];a&=15
        if n=='ADD': r[a]=(r[a]-b)&255
        elif n=='ROL': step(r,'ROL',a,(8-b%8)%8)
        elif n=='MIX': assert a!=b&15;r[a]=(r[a]-r[b&15])&255
        elif n=='MUL': r[a]=r[a]*pow(b|1,-1,256)&255
        else:
            if n=='XORMIX': assert a!=b&15
            step(r,n,a,b)
    c=lambda v:','.join(map(str,v))
    return f"{bytes(r).hex()}|{c(src)}|{c(mask)}|{c(perm)}|"+','.join(f'{k}:{m[k]}' for k in sorted(m))
def inv(j):
    d=j['observations'][0]['json'];it=L(d['items']);cc=L(d['class_counts']);tm=int(d['total_mass']);tf=int(d['total_flux'])
    cl=[list(itertools.combinations([x for x in it if x['class']==c],cc[c])) for c in range(len(cc))]
    def comb(gs):
        out=[(0,0,())]
        for g in gs:
            out=[(m+sum(x['mass'] for x in s),f+sum(x['flux'] for x in s),ids+tuple(x['id'] for x in s)) for m,f,ids in out for s in g]
        return out
    R={}
    for m,f,i in comb(cl[3:]): R.setdefault((m,f),[]).append(i)
    sols=[i+k for m,f,i in comb(cl[:3]) for k in R.get((tm-m,tf-f),())]
    assert len(sols)==1
    return ','.join(sorted(sols[0]))
SOLVERS={'Packed Oracle':vm,'Twofold Inventory':inv}
