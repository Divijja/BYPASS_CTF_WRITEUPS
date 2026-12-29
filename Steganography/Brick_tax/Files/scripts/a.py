import sys,struct,zlib
p=sys.argv[1]
d=open(p,'rb').read()
print(len(d),d[:8])
i=8
n=0
while i+8<=len(d):
    l=struct.unpack('>I',d[i:i+4])[0];t=d[i+4:i+8]
    crc=struct.unpack('>I',d[i+8+l:i+12+l])[0] if i+12+l<=len(d) else None
    if t!=b'IDAT' or n<3: print(i,t,l,'crc ok' if crc==zlib.crc32(d[i+4:i+8+l]) else 'BADCRC', d[i+8:i+8+min(l,80)] if t!=b'IDAT' else '')
    if t==b'IDAT': n+=1
    i+=12+l
    if t==b'IEND': break
print('idat',n,'trailing',len(d)-i,d[i:i+200])
from PIL import Image
import numpy as np
im=Image.open(p);print(im.mode,im.size,im.info.keys())
a=np.array(im)
if a.ndim==3:
    for c in range(a.shape[2]): print(c,a[...,c].min(),a[...,c].max(),len(np.unique(a[...,c])))
    print('R!=G',(a[...,0]!=a[...,1]).sum(),'G!=B',(a[...,1]!=a[...,2]).sum())
