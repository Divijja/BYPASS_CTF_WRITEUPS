# The Shifting Transmission (150 pts)

**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{ashes_remember_every_footstep_through_the_snow}`

## Overview

The challenge is a single AVI file (720x405, 12 fps, 780 frames). It shows the rules of a cipher, ten damaged 5x5 key grids and a 40-letter ciphertext. The job is to rebuild the changing key and decrypt the message.

## 1. Extracting the frames

I didn't have ffmpeg, so I dumped the frames with Python and OpenCV and tiled every tenth one into a contact sheet.

```python
import cv2

cap = cv2.VideoCapture("The_Shifting_Transmission.avi")
i = 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    cv2.imwrite(f"frames/{i:04d}.png", frame)
    i += 1
```

## 2. The rules

The protocol and operator log screens say:

- There are 10 exposures but only 8 genuine states. Two are corrupted.
- There is one 5x5 master square, with I and J sharing a cell. Blank cells are erased letters, and visible letters must not be altered.
- An amber notch marks the original top-left corner. Where it is lost, the orientation has to be inferred.
- **Key movement:** the first row walks down four times by swapping with the row below. The new top row then walks down three times. Columns never move. This gives 8 states.
- **Encryption:** 5 letters per state. Each letter moves one row down and one column right, wrapping at the edges.

So decryption moves one row up and one column left. Written as adjacent row swaps (rows numbered 0-4), the seven moves are `0-1, 1-2, 2-3, 3-4, 0-1, 1-2, 2-3`.

## 3. Transcribing the plates

Each string is a grid as displayed, row by row, with `.` for a blank.

| Plate | Rows | Notch shown at |
|---|---|---|
| G9 | `Z..W. .E... G...C ..... .B...` | bottom-left |
| M1 | `..B.. .R... C.... I...H .....` | lost |
| W2 | `..... ....N ..... ....L ..XVK` | lost |
| Q3 | `...O. ...T. .X.V. .P... L....` | bottom-left |
| H5 | `..B.. ...A. C..G. .T..M ...Z.` | lost |
| K6 | `...N. ..... ...C. .E... ..ZF.` | lost |
| F2 | `.Z... ..... ...QP ...D. ...B.` | bottom-left |
| B7 | `..... M..I. ..... S.... ..B.V` | lost |
| C3 | `O.... .E... Z.... ...V. ...YN` | lost |
| D8 | `....Z ....U .V... S.... ....F` | top-left |

The serials (G9, M1 and so on) are not state numbers, so the order has to come from the letters themselves.

## 4. Solving for the order

Every letter has one fixed home in the master square. Once a plate is assigned to a state and a rotation, undoing that state's row swaps tells you where each of its letters lives in the master. A valid assignment never puts one letter in two places or two letters in one cell.

I backtracked over all plates and rotations with that constraint, fixing the rotation wherever the notch survived.

```python
P = {'G9':("Z..W. .E... G...C ..... .B...",'BL'), 'M1':("..B.. .R... C.... I...H .....",None),
     'W2':("..... ....N ..... ....L ..XVK",None), 'Q3':("...O. ...T. .X.V. .P... L....",'BL'),
     'H5':("..B.. ...A. C..G. .T..M ...Z.",None), 'K6':("...N. ..... ...C. .E... ..ZF.",None),
     'F2':(".Z... ..... ...QP ...D. ...B.",'BL'), 'B7':("..... M..I. ..... S.... ..B.V",None),
     'C3':("O.... .E... Z.... ...V. ...YN",None), 'D8':("....Z ....U .V... S.... ....F",'TL')}

def rot(g):  # 90 degrees clockwise
    return [''.join(r) for r in zip(*g[::-1])]

turns = {'TL':0, 'BL':1, 'BR':2, 'TR':3}  # turns needed to put the notch top-left
O = {}
for name, (s, notch) in P.items():
    R = [s.split()]
    for _ in range(3):
        R.append(rot(R[-1]))
    O[name] = [(k, R[k]) for k in (range(4) if notch is None else [turns[notch]])]

perm = list(range(5))
states = [perm[:]]  # states[s][row] = master row shown at that row
for i in [0,1,2,3,0,1,2]:
    perm[i], perm[i+1] = perm[i+1], perm[i]
    states.append(perm[:])

sols = []
def go(s, used, pos, inv, chosen):
    if s == 8:
        sols.append((chosen, pos))
        return
    for name in P:
        if name in used:
            continue
        for k, g in O[name]:
            p, q, ok = dict(pos), dict(inv), True
            for r in range(5):
                for c in range(5):
                    l = g[r][c]
                    if l == '.':
                        continue
                    m = (states[s][r], c)
                    if p.setdefault(l, m) != m or q.setdefault(m, l) != l:
                        ok = False
            if ok:
                go(s+1, used | {name}, p, q, chosen + [(name, k)])

go(0, set(), {}, {}, [])

ct = "QYUOYXOFOFROXOGFXPSKNFYFOIFWCNKEUFUOVAKN"
for chosen, pos in sols:
    inv = {v: k for k, v in pos.items()}
    out = ''
    for i, l in enumerate(ct):
        st = states[(i//5) % 8]
        mr, c = pos[l]
        r = st.index(mr)
        out += inv[(st[(r-1) % 5], (c-1) % 5)]
    words, j = [], 0
    for w in [5,8,5,8,7,3,4]:
        words.append(out[j:j+w])
        j += w
    print(chosen, '_'.join(words).lower())
```

There is exactly **one** solution:

| State | Plate | Clockwise rotation |
|---|---|---|
| 1 | C3 | 180° |
| 2 | K6 | 270° |
| 3 | F2 | 90° |
| 4 | W2 | 180° |
| 5 | H5 | 270° |
| 6 | M1 | 270° |
| 7 | D8 | 0° |
| 8 | G9 | 90° |

B7 and Q3 are the two corrupted plates.

The master square is:

```
N Y C I F
K V X M W
L A G H Z
B D Q E U
S R P T O
```

## 5. Decrypting

The ciphertext on the final screen is:

```
QYUOY XOFOF ROXOG FXPSK
NFYFO IFWCN KEUFU OVAKN
```

The first block uses state 1, which is the master square itself. Moving each letter up one and left one gives:

`Q→A, Y→S, U→H, O→E, Y→S` = **ASHES**

Repeating this for each block with its own state, then splitting by the given word lengths (5-8-5-8-7-3-4), gives:

> ashes remember every footstep through the snow

## Flag

```
BYPASS_CTF{ashes_remember_every_footstep_through_the_snow}
```
