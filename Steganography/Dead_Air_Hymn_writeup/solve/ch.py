import numpy as np,hashlib,zlib,json,struct
from load import load
x,ch=load()
a=np.frombuffer(ch[b'nARC'],'<u2')&15
by=((a[0::2]<<4)|a[1::2][:len(a[0::2])]).astype(np.uint8).tobytes()
recs=[];i=0
while i+4<=len(by):
    n=int.from_bytes(by[i:i+4],'little')
    if n==0 or i+4+n>len(by): break
    recs.append(by[i+4:i+4+n]);i+=4+n
def dec(k,prev):
    c=recs[k-1]
    ks=hashlib.shake_256(b'DH'+struct.pack('>I',k)+prev.encode()).digest(len(c))
    return zlib.decompress(bytes(p^q for p,q in zip(c,ks)))
