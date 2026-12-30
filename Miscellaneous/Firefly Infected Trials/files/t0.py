import json,zlib,hashlib
j=json.load(open('restored.json'));c=j['configuration'];R=[int(h,16) for h in j['mask_rows']]
out=b''
for blk in j['observations']:
    piv={}
    for row,p in blk:
        v=R[row]
        for b in sorted(piv,reverse=True):
            if v>>b&1:v^=piv[b][0];p^=piv[b][1]
        if v:piv[v.bit_length()-1]=(v,p)
        elif p:print('inconsistent')
    x=0
    for b in sorted(piv):
        v,p=piv[b]
        x|=(p^(bin(v&x).count('1')&1))<<b
    out+=x.to_bytes(8,'little')
out=out[:c['dispatch_bytes']];print(out,zlib.crc32(out)==c['dispatch_crc'])
open('dispatch.bin','wb').write(out)
def opn(i,prev):
    ct=bytes.fromhex(j['archive'][i-1])
    s=hashlib.shake_256(c['domain'].encode()+i.to_bytes(4,'big')+prev.encode()).digest(len(ct))
    pt=bytes(a^b for a,b in zip(ct,s))
    try:return zlib.decompress(pt)
    except zlib.error:return None

def prev_of(n):
    """text keying record n"""
    if n==1:return out.decode()
    return open(f'ans{n-1:02}.txt').read()
def cases(n):
    return json.loads(open(f'rec{n:02}.json','rb').read())['cases']
def show(n,lim=1500):
    r=opn(n,prev_of(n))
    if r is None:print('LOCKED',n);return
    open(f'rec{n:02}.json','wb').write(r)
    if n>20 or r[:1]!=b'{':print(r[:500]);return
    print('=== record',n)
    for cs in cases(n):
        print(cs['record']);print(cs['specification'])
        for o in cs['observations']:print(o['name'],json.dumps(o.get('json',o))[:lim])
def answer(n,ans):
    open(f'ans{n:02}.txt','w',newline='').write('\n'.join(ans))
    print(ans if len(str(ans))<600 else str(ans)[:600])
    if n<20:show(n+1)
    else:
        print(opn(21,prev_of(21)) if len(j['archive'])>20 else 'done')
def data(n,k=0):return cases(n)[k]['observations'][0]['json']

def gf2(n,eqs):
    """eqs: (mask,parity). returns particular solution, nullspace basis"""
    piv={}
    for v,p in eqs:
        for b,(pv,pp) in piv.items():
            if v>>b&1:v^=pv;p^=pp
        if v:
            h=v.bit_length()-1
            for b,(pv,pp) in list(piv.items()):
                if pv>>h&1:piv[b]=(pv^v,pp^p)
            piv[h]=(v,p)
        elif p:raise ValueError('inconsistent')
    x0=sum(1<<b for b,(v,p) in piv.items() if p)
    null=[(1<<f)|sum(1<<b for b,(v,p) in piv.items() if v>>f&1) for f in range(n) if f not in piv]
    return x0,null

def vm(traces,program,term,nreg,ops):
    """traces: (before list, instrs [(op,a,b)], exported list). returns list of (mapping, perm, initial)"""
    import itertools
    NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def step(r,name,a,b,inv=False):
        if name=='XOR':r[a]^=b
        elif name=='ADD':r[a]=(r[a]+(-b if inv else b))&255
        elif name=='ROL':
            k=(-b if inv else b)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
        elif name=='SWAP':r[a],r[b]=r[b],r[a]
        elif name=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))&255
        elif name=='MUL':
            m=b|1;r[a]=r[a]*(pow(m,-1,256) if inv else m)&255
        else:r[a]^=r[b]
    every=[i for t in traces for i in t[1]]+program
    res=[]
    for pm in itertools.permutations(NAMES):
        m=dict(zip(ops,pm))
        if any(m[o] in('SWAP','MIX','XORMIX') and (b>=nreg or a==b) for o,a,b in every):continue
        cand=[set(range(nreg)) for _ in range(nreg)]
        for before,ins,e in traces:
            r=list(before)
            for o,a,b in ins:step(r,m[o],a,b)
            for k in range(nreg):cand[k]&={i for i in range(nreg) if r[i]==e[k]}
            if not all(cand):break
        else:
            def match(k,used):
                if k==nreg:yield [];return
                for i in cand[k]-used:
                    for rest in match(k+1,used|{i}):yield [i]+rest
            for perm in itertools.islice(match(0,set()),10):
                r=[0]*nreg
                for k,i in enumerate(perm):r[i]=term[k]
                for o,a,b in program[::-1]:step(r,m[o],a,b,True)
                res.append((m,perm,bytes(r)))
    return res
