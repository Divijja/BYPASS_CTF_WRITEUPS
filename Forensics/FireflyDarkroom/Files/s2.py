import sys,struct,zlib,json
import numpy as np
from PIL import Image
f,o=sys.argv[1],sys.argv[2]
a=np.array(Image.open(f).convert('RGB')).astype(int)
ref,sus=a[:,:128],a[:,128:]
ch=lambda x,y:int(ref[y,x,2]!=sus[y,x,2])
bits=''.join(str(ch(3+5*c,4+6*r)^ch(1,4+6*r)) for r in range(19) for c in range(24))
msg=int(bits,2).to_bytes(57,'big'); print(msg, zlib.crc32(msg)==753699916)
d=open(f,'rb').read(); e=54+98304; n=struct.unpack('>I',d[e+4:e+8])[0]; p=e+8+n
pk=[]
while p<len(d):
    l=struct.unpack('>I',d[p:p+4])[0]; pk.append(d[p+4:p+4+l]); p+=4+l
print(len(pk),[len(x) for x in pk],p-len(d))
open(o+'/dispatch.bin','wb').write(msg)
import hashlib
x=pk[0]; ks=hashlib.shake_256(b'SN'+struct.pack('>I',1)+msg).digest(len(x))
pt=zlib.decompress(bytes(i^j for i,j in zip(x,ks)))
open(o+'/rec1.html','wb').write(pt); print(len(pt)); print(pt.decode()[:5000])
