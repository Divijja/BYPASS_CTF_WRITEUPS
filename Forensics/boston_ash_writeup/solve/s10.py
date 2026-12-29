import sys,json,hashlib,zlib,itertools;sys.path.append('.');import L
from collections import Counter,defaultdict
P=L.load(10);j=json.loads(P[0][1]['observations.json']);J=sorted(j['journal'],key=lambda r:r[0])
print(Counter(r[1] for r in J));print([r for r in J if r[1]!='xor'][:6])
for order in (J,j['journal']):
    st={k:bytes.fromhex(v) for k,v in j['initial'].items()};cp=[]
    try:
        for r in order:
            op=r[1];a=r[2:]
            if op=='xor':
                n,o,h=a;b=bytearray(st[n])
                for i,v in enumerate(bytes.fromhex(h)):b[o+i]^=v
                st[n]=bytes(b)
            elif op=='rename':st[a[1]]=st.pop(a[0])
            elif op=='checkpoint':
                if a and a[0] not in (None,''):cp.append((a[0],dict(st)))
                else:cp.append((None,dict(st)))
            elif op=='rollback':
                if a and a[0] not in (None,''):st=dict([c for c in cp if c[0]==a[0]][-1][1])
                else:st=dict(cp[-1][1])
            else:raise Exception(op)
        a0=st[j['target']].hex()
        ok=[x for x in (a0,) if hashlib.sha256(x.encode()).hexdigest()==j['answer_sha256']]
        print('ok',bool(ok))
        if ok:break
    except KeyError as e:print('err',e)
assert ok
j=json.loads(P[1][1]['observations.json']);G=defaultdict(list)
for s,k,pv,b,c in j['rows']:G[s].append((k,pv,b,c))
out=b''
for s in sorted(G):
    dec=[]
    for k,pv,b,c in G[s]:
        o=[];p=pv
        for x in b:p^=x^k;o.append(p)
        dec.append((k,pv,b,c,bytes(o)))
    found=set()
    # majority over stored bytes per (key,prev)
    cands=defaultdict(Counter)
    for k,pv,b,c,o in dec:
        d=[x^k for x in b];d[0]^=pv
        for i,x in enumerate(d):cands[i][x]+=1
    crcs={c for *_,c,o in dec}
    for ch in itertools.product(*[[v for v,_ in cands[i].most_common()] for i in range(8)]):
        p=0;o=[]
        for x in ch:p^=x;o.append(p)
        if zlib.crc32(bytes(o)) in crcs:found=bytes(o);break
    out+=found
a1=out.decode();assert hashlib.sha256(out).hexdigest()==j['answer_sha256']
L.save(10,a0+'\n'+a1)
