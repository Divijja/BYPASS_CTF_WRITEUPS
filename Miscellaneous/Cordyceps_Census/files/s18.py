import sys;sys.path.insert(0,'.')
from lib import *
P=load(18)
d=P[0][2]['observations.json'];pl={tuple(p) for p in d['plate']}
for sw in(0,1):
  for sx in(1,-1):
    for sy in(1,-1):
      for k in range(2,6):
        Q=[(l,k*sx*(y if sw else x),k*sy*(x if sw else y)) for l,x,y in d['base']]
        V=collections.Counter((a-x,b-y) for l,x,y in Q for a,b in pl)
        for t,c in V.items():
            if c==22: a1=','.join(sorted(l for l,x,y in Q if (x+t[0],y+t[1]) in pl))
assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
d=P[1][2]['parity-card.json'];N=d['width']**2;known={int(k):v for k,v in d['known'].items()}
U=[i for i in range(N) if i not in known];pos={c:i for i,c in enumerate(U)}
piv={}
for e in d['parities']:
    m=0;r=e['parity']
    for c in e['cells']:
        if c in known: r^=known[c]
        else: m^=1<<pos[c]
    for p,(pm,pr) in piv.items():
        if m>>p&1: m^=pm;r^=pr
    if not m: assert not r;continue
    p=m.bit_length()-1
    for q,(qm,qr) in list(piv.items()):
        if qm>>p&1: piv[q]=(qm^m,qr^r)
    piv[p]=(m,r)
free=[i for i in range(len(U)) if i not in piv];print('free',len(free))
for a in range(1<<len(free)):
    x=0
    for j,f in enumerate(free):
        if a>>j&1: x|=1<<f
    for p,(m,r) in piv.items():
        if (bin((m&~(1<<p))&x).count('1')+r)&1: x|=1<<p
    g=dict(known);g.update({c:x>>i&1 for i,c in enumerate(U)})
    s=''.join(str(g[i]) for i in range(N))
    if zlib.crc32(s.encode())==d['checksum']: break
else: raise Exception
open('a18.txt','w').write(a1+'\n'+s)
