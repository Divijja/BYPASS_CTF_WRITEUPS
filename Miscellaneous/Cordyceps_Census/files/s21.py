import sys;sys.path.insert(0,'.')
from lib import *
P=load(21)
d=P[0][2]['observations.json'];o=[]
for n,a in d['aliases']:
    c=[l for l,s in d['locations'] if sum(x==y for x,y in zip(a,s))==len(a)-11];assert len(c)==1,c;o+=c
a1=','.join(o);assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
D=P[1][2];card=D['card.json'];F=collections.defaultdict(set)
for k,v in D.items():
    if not k.endswith('.dat'): continue
    seq,par,ln,crc=struct.unpack('>HIHI',v[:12]);body=v[12:]
    if len(body)!=ln: continue
    out=bytearray();prev=0;key=(par^seq*41)&255
    for c in body: prev=c^prev^key;out.append(prev)
    if zlib.crc32(out)==crc: F[seq].add((par,crc,bytes(out)))
def rec(s,par,acc,last):
    if s not in F:
        if last==int(card['terminal_crc']):
            yield acc
        return
    for p,c,o in F[s]:
        if p==par: yield from rec(s+1,c,acc+o,c)
for z in rec(min(F),0,b'',0):
    if card['archive_sha256'] in (hashlib.sha256(z).hexdigest(),hashlib.sha256(z.rstrip(b'\0')).hexdigest(),hashlib.sha256(z[:int(card['size'])]).hexdigest()): break
else: raise Exception
a2=z[256:304].decode();print(a2);open('a21.txt','w').write(a1+'\n'+a2)
