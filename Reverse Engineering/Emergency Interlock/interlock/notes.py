import re,base64,json,hashlib,hmac,zlib,struct,sys
s=open(sys.argv[1]).read()
N=json.loads(base64.b64decode(re.search(r'\$comment NOTES4 (\S+) \$end',s).group(1)))
print({k:(v if k!='pages' else len(v)) for k,v in N.items()})
print([[k for k in p] for p in N['pages']][:2])
def dec(n,prev):
    p=N['pages'][n-1]
    key=hashlib.sha256(prev.encode()+bytes.fromhex(N['salt'])).digest()
    b=base64.b64decode(p['body']);ks=b'';c=0
    while len(ks)<len(b): ks+=hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest();c+=1
    pt=zlib.decompress(bytes(x^y for x,y in zip(b,ks)))
    h=[v for k,v in p.items() if k not in('body','number')]
    assert not h or hashlib.sha256(pt).hexdigest() in h,(h,)
    return pt.decode()
