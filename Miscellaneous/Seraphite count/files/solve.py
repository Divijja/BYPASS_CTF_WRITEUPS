import csv,json,itertools,hashlib,hmac,base64,zlib,struct,sys
csv.field_size_limit(10**9)
rows=list(csv.reader(open(sys.argv[1],encoding='utf-8')))
C=[json.loads(r[2]) for r in rows if r[0]=='census']
nb=json.loads([r for r in rows if r[0]=='notebook'][0][2])
pages={int(r[1]):json.loads(r[2]) for r in rows if r[0]=='page'}
bodies={}
for r in rows:
    if r[0]=='body':
        n,k=map(int,r[1].split(':')); bodies.setdefault(n,{})[k]=r[2]
perms=list(itertools.permutations(range(1,6)))
sols=[]
def go(g):
    r=len(g)
    if r==5: sols.append(g);return
    for p in perms:
        if any(p[c]==h[c] for h in g for c in range(5)):continue
        n=g+[list(p)]
        if all(n[a][b]+n[c][d]==s for a,b,c,d,s in C[0]['sums'] if a<=r and c<=r): go(n)
go([])
print('grid',len(sols))
L=[p for p in itertools.permutations(range(8)) if all(p.index(b)-p.index(a)==d for a,b,d in C[1]['offsets'])]
print('line',len(L))
W=[b for b in itertools.product((0,1),repeat=13) if all(sum(b[i] for i in g)==k for g,k in C[2]['counts'])]
print('wit',len(W))
ans=[sols[0],list(L[0]),list(W[0])]
s=json.dumps(ans,separators=(',',':'))
prev=hashlib.sha256(s.encode()).hexdigest()
print(s,prev)
salt=bytes.fromhex(nb['salt'])
def dec(n,pa):
    body=base64.b64decode(''.join(bodies[n][k] for k in sorted(bodies[n])))
    key=hashlib.sha256(pa.encode()+salt).digest()
    ks=b'';c=0
    while len(ks)<len(body):
        ks+=hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest();c+=1
    out=zlib.decompress(bytes(a^b for a,b in zip(body,ks)))
    assert hashlib.sha256(out).hexdigest()==pages[n]['sha256']
    return out.decode()
print(dec(1,prev))
