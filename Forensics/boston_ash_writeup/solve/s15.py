import sys,json,hashlib,zlib,base64;sys.path.append('.');import L,lib
from collections import defaultdict
P=L.load(15);j=json.loads(P[0][1]['observations.json']);b=base64.b64decode(j['image']);R={};i=0
while (i:=b.find(bytes.fromhex('9d5352'),i))>=0:
    s=i+3;i+=1
    ln=b[s+22] if s+22<len(b) else 0;body=b[s:s+23+ln];d=b[s+23+ln:s+39+ln];c=b[s+39+ln:s+43+ln]
    if len(c)==4 and hashlib.sha256(body).digest()[:16]==d and zlib.crc32(body+d).to_bytes(4,'big')==c:
        R[d]=(body[6:22],body[23:])
d=bytes.fromhex(j['terminal']);o=[]
while d!=bytes(16):p,pl=R[d];o.append(pl);d=p
a=b''.join(o[::-1]);assert hashlib.sha256(a).hexdigest()==j['answer_sha256'];a0=a.decode()
j=json.loads(P[1][1]['observations.json']);X=dict((l,x) for l,x in j['lane_calibration']);G=defaultdict(list)
for s,l,v in j['packets']:G[s].append((X[l],v))
out=[]
for s in sorted(G):
    out+=lib.solve_mod([[pow(x,k,257) for k in range(6)]+[v] for x,v in G[s]],6,257)
while out and out[-1]==0:out.pop()
a1=bytes(out);print(hashlib.sha256(a1).hexdigest()==j['answer_sha256'],a1)
L.save(15,a0+'\n'+a1.decode())
