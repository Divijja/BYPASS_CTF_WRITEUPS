import ast,base64,zlib,hashlib
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def alpha(j):
    o={x['name']:x['json'] for x in j['observations']};card=o['card.json'];m={}
    for e in L(card['examples']):
        std=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
        assert len(std)==len(e['encoded'])
        for a,b in zip(std,e['encoded']): assert m.setdefault(b,a)==a
    good={}
    for r in L(o['records.json']):
        if zlib.crc32(r['content'].encode())==int(r['crc32']): assert good.setdefault(r['order'],r['content'])==r['content']
    s=''.join(good[k] for k in sorted(good));miss=set(s)-set(m)
    assert not miss,miss
    t=''.join(m[c] for c in s);t+='='*(-len(t)%8);raw=base64.b32decode(t)
    assert hashlib.sha256(raw).hexdigest()==card['archive_sha256']
    return raw[256:304].decode()
def subset(j):
    d=j['observations'][0]['json'];w=L(d['weights']);S=int(d['sum']);C=int(d['check']);k=15
    def half(lo,hi):
        out=[(0,0,0,0)]
        for i in range(lo,hi): out+=[(a+w[i],b+(i+1)**3,c+1,m|1<<i) for a,b,c,m in out]
        return out
    R={}
    for a,b,c,m in half(17,34): R.setdefault((a,b,c),[]).append(m)
    sols=[m|n for a,b,c,m in half(0,17) for n in R.get((S-a,C-b,k-c),())]
    assert len(sols)==1,len(sols)
    return ','.join(str(i) for i in range(34) if sols[0]>>i&1)
SOLVERS={'Reordered Alphabet':alpha,'Subset Transcript':subset}
