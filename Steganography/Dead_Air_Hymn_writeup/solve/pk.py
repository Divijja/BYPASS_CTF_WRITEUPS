import json,zlib
j=json.load(open('sym.json'))
m={s:i for i,s in enumerate(j['pilot'])}
pk=[]
for s in j['out']['hi'][1:]:
    v=[m[c] for c in s]
    assert ''.join('%X'%a for a in v[:6])=='DABCA1'
    n=int(''.join('%X'%a for a in v[6:9]),16)
    bits=''.join(format(a,'04b') for a in v[9:])
    N=n*2
    cw=[''.join(bits[c*N+r] for c in range(7)) for r in range(N)]
    nib=[];fix=0
    for w in cw:
        b=[int(c) for c in w]
        syn=0
        for p,bit in enumerate(b,1):
            if bit: syn^=p
        if syn: b[syn-1]^=1;fix+=1
        nib.append('%x'%(b[2]*8+b[4]*4+b[5]*2+b[6]))
    by=bytes.fromhex(''.join(nib))
    ok=zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big')
    print(n,len(v)-9,fix,ok,by)
    pk.append(by)
P={p[2]:p for p in pk}
print(sorted(P),P and pk[0][3])
st=b''.join(P[i][9:9+P[i][8]] for i in sorted(P))
print(len(st),zlib.crc32(st)==int.from_bytes(pk[0][4:8],'big'))
out=zlib.decompress(st);print(out.decode())
open('stage1.txt','wb').write(out)
