from common import *
R=load(7);C=obs(R[0],'card.json');G=collections.defaultdict(dict)
for o in R[0]['observations']:
    if 'base64' in o:
        b=base64.b64decode(o['base64'])
        if zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big') and len(b)==7+C['block_bytes']: G[int.from_bytes(b[:2],'big')][b[2]]=b[3:-4]
out=b''
for s in sorted(G):
    d=G[s]
    for l in range(6):
        if l not in d:
            v=d[6]
            for k in range(6):
                if k!=l: v=bytes(a^b for a,b in zip(v,d[k]))
            d[l]=v
    out+=b''.join(d[l] for l in range(6))
out=out[:C['size']];assert hashlib.sha256(out).hexdigest()==C['archive_sha256'];a1=out[256:304].decode()
C=obs(R[1],'directory-card.json');blocks=collections.defaultdict(set)
for o in R[1]['observations']:
    if 'base64' not in o: continue
    b=base64.b64decode(o['base64']);st=b[8:]
    for rev in 'AB':
        if rev=='A': pt,od,L,crc=struct.unpack('<BBHI',b[:8])
        else: crc,od,pt,L=struct.unpack('>IBBH',b[:8])
        if L!=len(st) or L%2 or od>7: continue
        w=bytes(x^((pt^od*29)&255) for x in st);runs=bytearray()
        for i in range(0,L,2):
            cnt,val=(w[i],w[i+1]) if rev=='A' else (w[i+1],w[i])
            if cnt==0: break
            runs+=bytes([val])*cnt
        else:
            prev=0;p=bytearray()
            for d in runs: prev^=d;p.append(prev)
            if zlib.crc32(p)==crc: blocks[(od,pt)].add((crc,bytes(p)))
def dfs(i,tag,acc,last):
    if i==C['blocks']:
        return acc if last==C['terminal_crc32'] and hashlib.sha256(acc).hexdigest()==C['archive_sha256'] else None
    for crc,p in blocks.get((i%8,tag),()):
        r=dfs(i+1,crc&255,acc+p,crc)
        if r is not None: return r
a2=dfs(0,0,b'',0).decode();print(a1,a2[:200])
advance(7,[a1,a2])
