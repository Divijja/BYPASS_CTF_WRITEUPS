import pickle,itertools,hashlib,zlib,struct,collections
exec(open('s.py').read().split("print(badc")[0])
v=R[(b'LDP3',0)];anc='2b7ae6560ffc85c20fcb011739b0d505223f375cd631d15499638ba57b250cb4'
for combo in itertools.product(*[sorted(v[p]) for p in range(6)]):
    z=b''.join(x[1] for x in combo)
    try:m=zlib.decompress(z)
    except Exception as e:m=None
    print(hashlib.sha256(z).hexdigest()==anc,m and hashlib.sha256(m).hexdigest()==anc,m)
    if hashlib.sha256(z).hexdigest()==anc or (m and hashlib.sha256(m).hexdigest()==anc):open('dispatch','wb').write(m)
