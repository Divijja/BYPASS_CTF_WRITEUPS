import sys,json,struct,hashlib,hmac,zlib,itertools
import numpy as np
from PIL import Image
f,o=sys.argv[1],sys.argv[2]
d=open(f,'rb').read(); img=np.array(Image.open(f).convert('RGB')).astype(int)
i=d.find(b'SNTRAIL1'); n=struct.unpack('<I',d[i+8:i+12])[0]
J=json.loads(d[i+12:i+12+n]); ct=d[i+12+n:]
N=23; token=b''
forms=[lambda r,c:(r,c),lambda r,c:(c,-r),lambda r,c:(-r,-c),lambda r,c:(-c,r),lambda r,c:(r,-c),lambda r,c:(-r,c),lambda r,c:(c,r),lambda r,c:(-c,-r)]
for p in J['panels']:
    k=p['panel']; ref=img[:,48*k:48*k+23]; neg=img[:,48*k+25:48*k+48]
    A=p['anchors']; sols=[]
    for t,F in enumerate(forms):
        r0,c0,nr,nc=A[0]; a,b=F(r0,c0); dr,dc=(nr-a)%N,(nc-b)%N
        M=lambda r,c,F=F,dr=dr,dc=dc:((F(r,c)[0]+dr)%N,(F(r,c)[1]+dc)%N)
        if any(M(r,c)!=(x,y) for r,c,x,y in A): continue
        for perm in itertools.permutations(range(3)):
            off={tuple((neg[x,y]-ref[r,c][list(perm)])%256) for r,c,x,y in A}
            if len(off)==1: sols.append((t,dr,dc,perm,np.array(off.pop()),M))
    assert len(sols)==1,(k,len(sols))
    t,dr,dc,perm,off,M=sols[0]
    al=np.zeros_like(ref)
    for r in range(N):
        for c in range(N):
            x,y=M(r,c); al[r,c][list(perm)]=(neg[x,y]-off)%256
    diff=(al-ref+128)%256-128
    bits=''
    for r,c in p['readout_positions']:
        v=diff[r,c,(r+c)%3]; assert v in(1,-1),(k,r,c,v); bits+='1' if v==1 else '0'
    token+=int(bits,2).to_bytes(len(bits)//8,'big')
    print(k,t,dr,dc,perm,off,np.count_nonzero(diff))
tok=token.hex(); print("token",tok)
A=J['archive']; key=hashlib.sha256(tok.encode()).digest(); nonce=bytes.fromhex(A['nonce'])
ks=b''.join(hmac.new(key,nonce+struct.pack('>I',x),hashlib.sha256).digest() for x in range(len(ct)//32+1))
pt=zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
print(len(pt),hashlib.sha256(pt).hexdigest()==A['sha256'],pt[:64])
open(o+'/stage2.bmp','wb').write(pt)
Image.open(o+'/stage2.bmp').save(o+'/stage2.png'); print(Image.open(o+'/stage2.bmp').size)
print(pt.find(b'SNTRAIL'),pt.find(b'BYPASS'))
