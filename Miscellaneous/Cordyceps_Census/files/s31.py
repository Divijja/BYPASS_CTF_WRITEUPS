import sys;sys.path.insert(0,'.')
from lib import *
P=load(31)
d=P[0][2]['seating.json'];N=d['names'];K=d['constraints'];sols=[]
def ok(pos):
    for c in K:
        if c['a'] in pos and c['b'] in pos:
            x,y=pos[c['a']],pos[c['b']];v=c.get('value');k=c['kind']
            if k=='distance' and abs(x-y)!=v: return False
            if k=='before' and not x<y: return False
            if k=='parity' and abs(x-y)%2!=v: return False
            if k=='gap' and abs(x-y)<v: return False
    return True
def rec(s,pos):
    if s==10: sols.append(','.join(sorted(pos,key=pos.get)));return
    for n in N:
        if n not in pos:
            pos[n]=s
            if ok(pos): rec(s+1,pos)
            del pos[n]
rec(0,{});assert len(sols)==1,len(sols);a1=sols[0]
D=P[1][2];card=D['directory-card.json'];cnt=int(card['blocks'])
B=collections.defaultdict(set)
for k,v in D.items():
    if not k.endswith('.bin'): continue
    for rev in 'AB':
        if rev=='A': par,o,ln,crc=struct.unpack('<BBHI',v[:8])
        else: crc,o,par,ln=struct.unpack('>IBBH',v[:8])
        body=v[8:]
        if ln!=len(body) or ln%2: continue
        w=bytes(b^((par^(o*29))&255) for b in body);out=bytearray();prev=0;good=True
        for i in range(0,ln,2):
            n,val=(w[i],w[i+1]) if rev=='A' else (w[i+1],w[i])
            if not n: good=False;break
            for _ in range(n): prev^=val;out.append(prev)
        if good and zlib.crc32(out)==crc: B[o,par].add((crc,bytes(out)))
def rec2(i,par,acc,last):
    if i==cnt:
        if last==int(card['terminal_crc32']) and hashlib.sha256(acc).hexdigest()==card['archive_sha256']: yield acc
        return
    for crc,o in B.get((i%8,par),()):
        yield from rec2(i+1,crc&255,acc+o,crc)
a2=next(rec2(0,0,b'',0)).decode()
open('a31.txt','w').write(a1+'\n'+a2);print(a2[:100])
