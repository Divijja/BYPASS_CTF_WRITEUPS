exec(open('pcap.py').read())
import zlib,json,hashlib,hmac,base64
pls=[(s,u[8:struct.unpack('>H',u[4:6])[0]]) for n,s,i,u in ALL]
good=lambda b: zlib.crc32(b[:-4])==struct.unpack('>I',b[-4:])[0]
ctl=[p for s,p in pls if p.startswith(b'WLCCTRL')][0]
C=json.loads(ctl[8:].decode() if ctl[-1:]==b'}' else ctl[8:-4])
token=b''
for st in C['streams']:
    masks={bytes(x^y for x,y in zip(bytes.fromhex(a),bytes.fromhex(b))) for a,b in st['calibration']}
    assert len(masks)==1,masks
    m=masks.pop(); got=collections.defaultdict(set)
    for s,p in pls:
        if p[:4]==b'WLC4' and len(p)==14 and good(p) and p[4]==st['id'] and p[7]==st['epoch']:
            i=(struct.unpack('>H',p[5:7])[0]-st['start_sequence'])%65536
            if i<st['bytes']//2: got[i].add(p[8:10])
    print(st['id'],{i:len(v) for i,v in got.items() if len(v)>1},len(got))
    out=b''.join(bytes(c^m[(2*i+j)%4] for j,c in enumerate(next(iter(got[i])))) for i in range(10))
    print(' ',out.hex(),hashlib.sha256(out).hexdigest()==st['sha256'])
    token+=out
token=token.hex();print('token',token)
notes={}
for s,p in pls:
    if p[:4]==b'NOTE' and good(p): notes.setdefault(struct.unpack('>I',p[4:8])[0],set()).add(p[8:-4])
print(len(notes),sorted(notes)[-1],[k for k,v in notes.items() if len(v)>1])
blob=b''.join(next(iter(notes[i])) for i in sorted(notes))
print(hashlib.sha256(blob).hexdigest()==C['notebook_sha256'])
N=json.loads(blob);open('notes.json','w').write(json.dumps(N));open('token.txt','w').write(token)
print({k:v for k,v in N.items() if k!='pages'},len(N['pages']))
