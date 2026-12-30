import sys,json,re,base64,hashlib,hmac,zlib
t=open(sys.argv[1]).read()
i=t.index('{',t.index('CONFIG9')); C,_=json.JSONDecoder().raw_decode(t[i:])
ct=base64.b64decode(re.search(r'SEALED9\s+([A-Za-z0-9+/=\s]+?)\s*\$end',t)[1])
body=t[t.index('$enddefinitions'):]
body=re.sub(r'\$comment.*?\$end','',body,flags=re.S)
v={};S=[]
for blk in re.split(r'^#',body,flags=re.M)[1:]:
    old=v.get('!')
    for l in blk.split('\n')[1:]:
        l=l.strip()
        if not l or l[0]=='$':continue
        if l[0]=='b': a,b=l[1:].split(); v[b]=a
        else: v[l[1:]]=l[0]
    if old is not None and old!=v['!']: S.append(('rising' if v['!']=='1' else 'falling',dict(v)))
out=b''
for m in C['modules']:
    cap=[s for e,s in S if e==m['active_edge'] and s['"']=='1' and int(s['$'],2)==m['module']]
    tr=[int(s['&'],2) for s in cap if s['#']=='1']; W=m['training_words']
    da=[(int(s['%'],2),int(s['&'],2)) for s in cap if s['#']=='0']
    mask=tr[W.index(0)]; P={k:tr[W.index(1<<k)]^mask for k in range(12)}
    def enc(w):
        r=mask
        for k in range(12):
            if w>>k&1:r^=P[k]
        return r
    ok=len(tr)==len(W) and all(enc(w)==r for w,r in zip(W,tr))
    inv={enc(w):w for w in range(4096)}
    d={};fix=0;bad=0
    for g,r in da:
        q=0;x=g
        while x:q^=x;x>>=1
        w=inv[r];s=0
        for k in range(12):
            if w>>k&1:s^=k+1
        if s: fix+=1; bad+=s>12; w^=1<<(s-1) if s<=12 else 0
        b=sum((w>>(p-1)&1)<<n for n,p in enumerate([3,5,6,7,9,10,11,12]))
        d.setdefault((q-m['start_sequence'])%256,set()).add(b)
    print(m['module'],len(tr),ok,len(da),sorted(d)==list(range(m['data_count'])),'fix',fix,'bad',bad,'conflict',[k for k in d if len(d[k])>1])
    p=0
    for k in sorted(d): p^=min(d[k]); out+=bytes([p])
tok=out.hex();print(tok)
A=C['archive'];key=hashlib.sha256(tok.encode()).digest();n=bytes.fromhex(A['nonce'])
ks=b''.join(hmac.new(key,n+c.to_bytes(4,'big'),hashlib.sha256).digest() for c in range(len(ct)//32+1))
o=zlib.decompressobj().decompress(bytes(a^b for a,b in zip(ct,ks)),50_000_000)
print(len(o),hashlib.sha256(o).hexdigest()==A['sha256']);open(sys.argv[2],'wb').write(o)
print(o[:3000])
