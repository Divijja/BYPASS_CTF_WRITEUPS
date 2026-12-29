import numpy as np
from PIL import Image
C=np.load('../c.npy')
for sx,sy in ((0,0),(1,0),(3,5)):
    s=C[72+24*sy:96+24*sy,56+24*sx:80+24*sx]
    print(sx,sy)
    for r in s: print(''.join(map(str,r)))
Image.fromarray((C*85).astype(np.uint8)[50:62,0:270]).resize((1620,72),0).save('../cb.png')
o=C.copy(); o[72:312,56:296]=0; o[:70]=0
print('nonzero outside', (o!=0).sum())
