import sys,json,hashlib,zlib,struct;sys.path.append('.');import L
P=L.load(13);F=P[0][1];print([n for n in F if not n.startswith('blocks')])
card=json.loads(next(b for n,b in F.items() if not n.startswith('blocks')))
print(card);V={}
for n,b in F.items():
    if not n.startswith('blocks'):continue
    s,pc,ln,crc=struct.unpack('>HIHI',b[:12])
    if ln!=len(b)-12:continue
    k=(pc^(s*41))&255;p=0;o=bytearray()
    for x in b[12:]:p^=x^k;o.append(p)
    if zlib.crc32(o)==crc:V[(s,pc)]=(crc,bytes(o))
s=0;pc=0;out=b''
while (s,pc) in V or (s+0,pc) in V:
    pc2,d=V[(s,pc)];out+=d;pc=pc2;s+=1
sh=next(v for k,v in card.items() if 'sha' in k);print(len(out),len(V),s,pc)
assert hashlib.sha256(out).hexdigest()==sh
a0=out[256:304].decode()
j=json.loads(P[1][1]['observations.json']);p={}
for x,u,v in j['probes']:assert p.setdefault(u,v)==v
assert len(p)==43;inv={v:k for k,v in p.items()}
a1=','.join(str(inv[t]) for t in j['target']);assert hashlib.sha256(a1.encode()).hexdigest()==j['answer_sha256']
L.save(13,a0+'\n'+a1)
