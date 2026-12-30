import zlib
L=open('b.txt').read().split('\n')
pk=[L[i+1] for i,l in enumerate(L) if ' res ' in l]
KEY=lambda s:s.replace('*','E').replace('#','F')
pil=KEY(pk[0]);assert len(set(pil))==16
inv={c:'0123456789ABCDEF'[i] for i,c in enumerate(pil)}
got={}
for p in pk[1:]:
    t=''.join(inv[c] for c in KEY(p))
    bits=''.join(f'{int(c,16):04b}' for c in t[9:])
    print(t[:9],len(t)-9,end=' ')
    N=len(bits)//7
    cw=[[int(bits[c*N+r]) for c in range(7)] for r in range(N)]
    nib=[];fix=0
    for w in cw:
        p1,p2,d1,p3,d2,d3,d4=w
        s=(p1^d1^d2^d4)+2*(p2^d1^d3^d4)+4*(p3^d2^d3^d4)
        if s:w[s-1]^=1;fix+=1
        nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
    b=bytes(nib[i]*16+nib[i+1] for i in range(0,N-1,2))
    n=b[8] if len(b)>8 else 0
    body=b[:9+n];ok=zlib.crc32(body).to_bytes(4,'big')==b[9+n:13+n]
    print(N,fix,b[:9].hex(),n,ok)
    got.setdefault(b[2],[]).append(b[9:9+n]); crc=b[4:8]
import itertools
for k in sorted(got): print(k,[g.hex() for g in got[k]])
for c in itertools.product(*[got[k] for k in sorted(got)]):
    st=b''.join(c)
    if zlib.crc32(st).to_bytes(4,'big')==crc:
        o=zlib.decompress(st);print('OK',o);open('out/dispatch.bin','wb').write(o);break
