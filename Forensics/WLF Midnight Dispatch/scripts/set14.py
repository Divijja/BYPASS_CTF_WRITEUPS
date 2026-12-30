from common import *
R=load(14);J=obs(R[0],'observations.json');img=base64.b64decode(J['image']);print([k for k in J if k!='image'],{k:J[k] for k in J if k!='image'})
by={}
for m in re.finditer(re.escape(b'\x9d\x53\x52'),img):
    o=m.start()+3
    if o+23>len(img): continue
    L=img[o+22];end=o+23+L;rec=img[o:end+16]
    if end+20<=len(img) and hashlib.sha256(img[o:end]).digest()[:16]==img[end:end+16] and zlib.crc32(rec)==int.from_bytes(img[end+16:end+20],'big'):
        by[img[end:end+16]]=(int.from_bytes(img[o:o+2],'big'),img[o+6:o+22],img[o+23:end])
term=next(bytes.fromhex(v) for k,v in J.items() if 'terminal' in k);d=term;ch=[]
while d!=bytes(16): x=by[d];ch.append(x);d=x[1]
a1=b''.join(x[2] for x in ch[::-1]).decode();print(a1,len(by))
C=obs(R[1],'card.json');print({k:v for k,v in C.items() if k!='calibration'})
data=base64.b64decode(obs(R[1],'capture.bin'))
(s,mu,bi),=[max((sum((m*x+b)&255==y for x,y in C['calibration']),m,b) for m in range(1,256,2) for b in range(256)) for _ in [0]]
inv=pow(mu,-1,256);found=None
for iv in [C.get('initial_feedback',C.get('iv',0))]+list(range(256)):
    prev=iv;out=bytearray()
    for c in data: out.append((((c-bi)*inv)&255)^prev);prev=c
    if hashlib.sha256(out[:C['size']]).hexdigest()==C['archive_sha256']: found=out;break
a2=found[256:304].decode();print(a2)
advance(14,[a1,a2])
