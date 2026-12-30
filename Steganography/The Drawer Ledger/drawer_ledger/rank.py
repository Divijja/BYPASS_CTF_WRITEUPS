"""PNG -> r.npy (which duplicate of its colour each pixel uses) and C.npy (colour id)."""
import sys, collections
import numpy as np
from PIL import Image

im = Image.open(sys.argv[1])
pal = im.getpalette()
groups = collections.defaultdict(list)
for k in range(256):
    groups[tuple(pal[3 * k:3 * k + 3])].append(k)
rank = np.zeros(256, np.uint8)
cid = np.zeros(256, np.int64)
for n, ks in enumerate(groups.values()):
    for r, k in enumerate(ks):
        rank[k] = r
        cid[k] = n
a = np.array(im)
np.save('r.npy', rank[a])
np.save('C.npy', cid[a])
print(len(groups), 'colours')
