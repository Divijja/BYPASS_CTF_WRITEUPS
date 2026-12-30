from common import *
R=load(12);J=obs(R[0],'capture.json');K=obs(R[0],'codebook-calibration.json')
def enc(n):
    c=[0]*8;c[3],c[5],c[6],c[7]=[(n>>i)&1 for i in (3,2,1,0)]
    for p in (1,2,4): c[p]=sum(c[i] for i in range(1,8) if i&p and i!=p)&1
    return c[1:]
cw=[enc(n) for n in range(16)];T=K['training'];perm=[];pol=[]
for j in range(7):
    s,i,m=max((sum(cw[n][i]^m==o[j] for n,o in T),i,m) for i in range(7) for m in (0,1));perm.append(i);pol.append(m)
assert len(set(perm))==7
tg={t['tag']:t['actual_plane'] for t in K['plane_tags']};W=J['word_count'];words=[[0]*7 for _ in range(W)]
for k,tag in enumerate(J['planes']):
    for w in range(W): words[w][tg[tag]]=int(J['bits'][k*W+w])
nib=[]
for o in words:
    c=[0]*7
    for j in range(7): c[perm[j]]=o[j]^pol[j]
    nib.append(min(range(16),key=lambda n:sum(a!=b for a,b in zip(cw[n],c))))
data=bytes(nib[i]<<4|nib[i+1] for i in range(0,W,2));msg=data[:-4]
print(zlib.crc32(msg)==int.from_bytes(data[-4:],'big'))
a1=msg.decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol));print(a1)
J=obs(R[1],'observations.json');fr=collections.defaultdict(lambda:collections.defaultdict(set))
for h in J['pages']:
    b=bytes.fromhex(h)
    if zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'little'):
        fid,i,c=struct.unpack('<IBB',b[:6]);fr[(fid,c)][i].add(b[6:-4])
F=[]
for (fid,c),d in fr.items():
    if len(d)==c:
        for comb in itertools.product(*[d[i] for i in range(c)]):
            f=b''.join(comb)
            if len(f)==38 and zlib.crc32(f[:-4])==int.from_bytes(f[-4:],'little'):
                dg=hashlib.blake2s(f[:-16],digest_size=12).digest()
                if dg==f[-16:-4]: F.append((int.from_bytes(f[:2],'little'),f[2:14],f[14:22],dg))
by={x[3]:x for x in F};d=bytes.fromhex(J['terminal']);ch=[]
while d!=bytes(12): x=by[d];ch.append(x);d=x[1]
a2=b''.join(x[2] for x in ch[::-1]).decode();print(a2,hashlib.sha256(a2.encode()).hexdigest()==J['answer_sha256'],len(F))
advance(12,[a1,a2])
