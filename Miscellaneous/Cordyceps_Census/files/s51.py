import sys;sys.path.insert(0,'.')
from lib import *
P=load(51)
d=P[0][2]['observations.json']
a1=None
for J in(sorted(d['journal'],key=lambda e:e[0]),d['journal']):
    st={k:bytearray.fromhex(v) for k,v in d['initial'].items()};cp={}
    try:
        for e in J:
            op=e[1]
            if op=='xor':
                for i,b in enumerate(bytes.fromhex(e[4])): st[e[2]][int(e[3])+i]^=b
            elif op=='rename': st[e[3]]=st.pop(e[2])
            elif op=='checkpoint': cp[e[2]]={k:bytearray(v) for k,v in st.items()}
            elif op=='rollback': st={k:bytearray(v) for k,v in cp[e[2]].items()}
        h=st[d['target']].hex()
    except (KeyError,IndexError) as ex: print('err',ex);continue
    if hashlib.sha256(h.encode()).hexdigest()==d['answer_sha256'] or hashlib.sha256(bytes.fromhex(h)).hexdigest()==d['answer_sha256']: a1=h;break
assert a1
D=P[1][2];card=D['card.json']; st=collections.defaultdict(dict)
for k,v in D.items():
    if k.endswith('.bin'):
        assert zlib.crc32(v[:-4])==struct.unpack('>I',v[-4:])[0]
        st[struct.unpack('>H',v[:2])[0]][v[2]]=v[3:-4]
out=b''
for s in sorted(st):
    L=st[s];m=[i for i in range(7) if i not in L]; assert len(m)==1
    L[m[0]]=bytes(__import__('functools').reduce(lambda a,b:a^b,t) for t in zip(*[L[i] for i in L]))
    out+=b''.join(L[i] for i in range(6))
for z in (out.rstrip(b'\0'),out[:int(card['size'])]):
    if hashlib.sha256(z).hexdigest()==card['archive_sha256']: break
else: print('sha mismatch',len(out),card)
a2=out[256:304].decode(); open('a51.txt','w').write(a1+'\n'+a2);print(a1[:50],a2)
