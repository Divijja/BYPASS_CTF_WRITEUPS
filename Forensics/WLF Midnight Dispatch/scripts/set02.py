from common import *
R=load(2)
J=obs(R[0],'capture.json');K=obs(R[0],'known-experiments.json')
par=lambda v:bin(v).count('1')&1
def states(bits):
    h=0;o=[]
    for b in bits:
        x=h<<1|int(b);o.append(x);h=x&15
    return o
ms=[];ps=[]
for ch in range(3):
    best=sorted((sum((par(x&m)^pl)!=int(t['output'][3*i+ch]) for t in K['training'] for i,x in enumerate(states(t['input']))),m,pl) for m in range(1,32) for pl in (0,1))[:2]
    print(best);ms.append(best[0][1]);ps.append(best[0][2])
e=J['encoded'];paths={0:(0,'')}
for i in range(len(e)//3):
    new={}
    for h,(c,s) in paths.items():
        for b in (0,1):
            x=h<<1|b;cost=c+sum((par(x&ms[j])^ps[j])!=int(e[3*i+j]) for j in range(3));n=x&15
            if n not in new or cost<new[n][0]: new[n]=(cost,s+str(b))
    paths=new
c,s=paths[0];s=s[:-4];data=int(s,2).to_bytes(len(s)//8,'big');msg=data[:-4]
print(c,len(s)%8,msg,zlib.crc32(msg)==int.from_bytes(data[-4:],'big'))
a1=msg.decode()+'|'+','.join(map(str,ms))+'|'+''.join(map(str,ps))
C=obs(R[1],'card.json');fr=collections.defaultdict(list)
for o in R[1]['observations']:
    if 'base64' in o:
        b=base64.b64decode(o['base64']);seq,pc,L,crc=struct.unpack('>HIHI',b[:12])
        if len(b)!=12+L: continue
        prev=0;out=bytearray()
        for x in b[12:]:
            prev=x^prev^((pc^seq*41)&255);out.append(prev)
        if zlib.crc32(out)==crc: fr[seq].append((pc,crc,bytes(out)))
def chain(s,pc,acc):
    if len(acc)>=C['size']:
        if len(acc)==C['size'] and pc==C['terminal_crc'] and hashlib.sha256(acc).hexdigest()==C['archive_sha256']: return acc
        return None
    for p,c,o in fr.get(s,[]):
        if p==pc:
            r=chain(s+1,c,acc+o)
            if r: return r
st=chain(0,0,b'');a2=st[256:304].decode();print(a2)
advance(2,[a1,a2])
