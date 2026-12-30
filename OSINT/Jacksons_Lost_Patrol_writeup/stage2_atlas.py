"""Stage 2: place the six plates on the atlas, read the numbered letters, base32-decode.
Usage: python stage2_atlas.py recovered.png output_folder
The plate label positions and the 92 letters were read by eye; montage.png lets you check them."""
import sys, itertools, base64, os
from PIL import Image

im = Image.open(sys.argv[1]).convert('RGB'); W = im.load(); out = sys.argv[2]

# 96x96 atlas: 10 px cells starting at (35, 90). Reduce colours to the 7 palette entries.
from collections import Counter
raw = [[W[35+10*x, 90+10*y] for x in range(96)] for y in range(96)]
pal = [v for v, _ in Counter(v for r in raw for v in r).most_common(7)]
near = lambda v: min(range(7), key=lambda i: sum((a-b)**2 for a, b in zip(pal[i], v)))
G = [[near(v) for v in r] for r in raw]

# Each plate is 11x11 cells of 25 px. Search all positions and 8 orientations.
origins = [(1020,112), (1308,112), (1596,112), (1020,438), (1308,438), (1596,438)]
cand = {}
for name, (x0, y0) in zip('ABCDEF', origins):
    g = [[near(W[x0+25*i+2, y0+25*j+2]) for i in range(11)] for j in range(11)]
    ors = []
    for r in range(4):
        ors += [(r, 0, g), (r, 1, [q[::-1] for q in g])]
        g = [list(q) for q in zip(*g[::-1])]
    hits = []
    for r, fl, o in ors:
        for y in range(86):
            for x in range(86):
                e = 0
                for dy in range(11):
                    for dx in range(11):
                        e += G[y+dy][x+dx] != o[dy][dx]
                    if e > 30: break
                if e <= 30: hits.append((e, x+5, y+5, r, fl))
    best = min(h[0] for h in hits)
    cand[name] = [h for h in hits if h[0] == best]
    print(name, 'candidates (errors, x, y, rotation, flip):', cand[name])

# "Survey R2 - 1 bad": squared distances between plate centres, one entry is wrong.
t = ("AE 921 DE 784 AD 1568 BD 980 BE 980 BF 3332 CF 8036 CE 2548 BC 5096 "
     "AC 5684 DF 5096 AF 1960 CD 1764 EF 1960 AB 196").split()
R2 = dict(zip(t[::2], map(int, t[1::2])))
res = []
for pick in itertools.product(*[cand[k] for k in 'ABCDEF']):
    p = dict(zip('ABCDEF', pick))
    bad = [k for k, v in R2.items()
           if (p[k[0]][1]-p[k[1]][1])**2 + (p[k[0]][2]-p[k[1]][2])**2 != v]
    res.append((len(bad), bad, p))
res.sort(key=lambda r: r[0])
assert res[0][0] == 1 and res[1][0] > 1
place = res[0][2]
print('wrong distance entry:', res[0][1])

# number:column,row of every labelled cell on each plate (read by eye)
L = {
 'A': "10:9,3 15:4,5 06:2,6 04:5,6 13:7,6 03:3,7 02:7,7 12:9,7 16:5,8 05:8,8 01:1,9 08:5,9 11:6,9 14:0,10 09:2,10 07:6,10",
 'B': "07:1,0 13:6,0 01:4,1 15:9,2 06:3,3 02:7,3 08:3,4 04:4,5 16:1,6 14:7,6 10:8,6 09:10,6 05:7,9 03:10,9 11:3,10 12:7,10",
 'C': "02:0,0 05:1,0 06:2,0 04:7,0 11:6,1 10:5,3 14:0,4 07:4,5 13:9,5 08:7,7 09:8,7 01:0,8 15:9,8 12:7,9 03:1,10",
 'D': "03:3,0 13:9,0 15:0,2 02:2,2 14:3,2 08:9,2 07:1,4 05:8,4 04:3,6 09:5,6 01:0,7 11:7,8 12:4,9 10:7,9 06:5,10",
 'E': "03:8,0 09:10,0 14:4,1 05:9,1 15:1,2 10:7,4 11:9,5 07:2,6 12:10,6 08:7,7 06:6,8 13:0,9 04:0,10 01:2,10 02:9,10",
 'F': "03:6,0 05:3,1 13:6,3 01:2,4 04:3,4 07:5,4 12:6,4 14:8,4 09:7,5 10:0,6 15:1,6 06:6,8 02:5,9 08:6,9 11:0,10",
}
M = Image.new('RGB', (16*60, 6*70), 'white')
for row, name in enumerate('ABCDEF'):
    pts = {int(a): tuple(map(int, b.split(','))) for a, b in (s.split(':') for s in L[name].split())}
    _, cx, cy, r, fl = place[name]
    for col, n in enumerate(sorted(pts)):
        i, j = pts[n]
        for _ in range(r): i, j = 10-j, i
        if fl: i = 10-i
        x, y = cx-5+i, cy-5+j
        M.paste(im.crop((35+10*x, 90+10*y, 45+10*x, 100+10*y)).resize((50, 50), 0), (col*60+5, row*70+10))
M.save(os.path.join(out, 'montage.png'))

# the letters shown in montage.png, one string per plate
letters = ['IREVGUCBKRBUQLKC', 'IFBDENBSGYYUMRRU', 'GUYEINKGGAYDQMK',
           'CGRDEIOKFIQ4DIR', 'KFGU2DSQKCGRDDA', 'RKEIMZDGQKEGJDA']
s = ''.join(letters)
dispatch = base64.b32decode(s + '=' * (-len(s) % 8)).decode()
print('base32:', s)
print('dispatch:', dispatch)
open(os.path.join(out, 'dispatch.txt'), 'w').write(dispatch)
