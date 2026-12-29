exec(open('chain.py').read())
d=json.loads(open('page16.json').read())['evidence'][0]['json']
G=collections.defaultdict(lambda:collections.defaultdict(set));cnt={}
for h in d['pages']:
    b=bytes.fromhex(h)
    if zlib.crc32(b[:-4])!=struct.unpack('<I',b[-4:])[0]: continue
    fid,i,n=struct.unpack('<IBB',b[:6]);G[fid][i].add(b[6:-4]);cnt[fid]=n
R={}
for fid,fr_ in G.items():
    n=cnt[fid]
    if set(range(n))-set(fr_): continue
    for combo in itertools.product(*[fr_[i] for i in range(n)]):
        f=b''.join(combo)
        if len(f)==38 and zlib.crc32(f[:-4])==struct.unpack('<I',f[-4:])[0] and hashlib.blake2s(f[:-16],digest_size=12).digest()==f[-16:-4]:
            R[f[-16:-4]]=(f[2:14],f[14:22],struct.unpack('<H',f[:2])[0])
cur=bytes.fromhex(d['terminal']);out=[]
while cur!=bytes(12):
    par,pay,seq=R[cur];out.append(pay);cur=par
ans=b''.join(out[::-1]).decode();print(len(R),ans,hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
open('ans16.txt','w').write(ans);r=page(17,ans);print(r[:9000],len(r))
