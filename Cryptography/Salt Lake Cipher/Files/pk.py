import json,zlib,itertools,struct
S=json.load(open('polys.json'))
polys=[S[0][0],S[0][1],S[1][0],S[1][1]]
for i,q in enumerate(polys): print(i,b''.join(struct.pack('>H',v) for v in q))
for k in (2,4):
  for perm in itertools.permutations(range(4),k):
    b=b''.join(struct.pack('>H',v) for i in perm for v in polys[i])
    n=struct.unpack('>H',b[:2])[0]
    if n+6<=len(b) and zlib.crc32(b[2:2+n]).to_bytes(4,'big')==b[2+n:6+n]:
        print('OK',perm,n,b[2:2+n]); open('dispatch.txt','wb').write(b[2:2+n])
