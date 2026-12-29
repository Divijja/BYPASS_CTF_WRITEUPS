import sys;sys.path.insert(0,'.')
from lib import *
P=load(42)
d=P[0][2]['observations.json']
a1=None
for J in(sorted(d['journal'],key=lambda e:e[0]),d['journal']):
    st={k:bytearray.fromhex(v) for k,v in d['initial'].items()};cp={}
    try:
        for e in J:
            op=e[1]
            if op=='xor':
                for i,b in enumerate(bytes.fromhex(e[4])): st[e[2]][e[3]+i]^=b
            elif op=='rename': st[e[3]]=st.pop(e[2])
            elif op=='checkpoint': cp[e[2]]={k:bytearray(v) for k,v in st.items()}
            elif op=='rollback': st={k:bytearray(v) for k,v in cp[e[2]].items()}
        h=st[d['target']].hex()
    except (KeyError,IndexError) as ex: print('err',ex);continue
    if hashlib.sha256(h.encode()).hexdigest()==d['answer_sha256'] or hashlib.sha256(bytes.fromhex(h)).hexdigest()==d['answer_sha256']: a1=h;break
assert a1
d=P[1][2]['observations.json']
T={(s,o):(i,n) for s,i,o,n in d['probes']};s=0;m=[]
for o in d['target']: i,s=T[s,o];m.append(i)
a2=None
for sep in('',','):
    c=sep.join(map(str,m))
    if hashlib.sha256(c.encode()).hexdigest()==d['answer_sha256']: a2=c
assert a2
open('a42.txt','w').write(a1+'\n'+a2);print(a1,a2)
