import numpy as np
from PIL import Image
z=np.load('../g.npz'); W=np.load('../w.npy'); C=(z['p']%4)^W
np.save('../c.npy',C)
Image.fromarray((C*85).astype(np.uint8)[:72,:272]).resize((1632,432),0).save('../text.png')
Image.fromarray((C*85).astype(np.uint8)[68:,48:]).resize((1525,1425),0).save('../stones.png')
print(np.bincount(C[:70].ravel()), np.bincount(C[320:].ravel()))
