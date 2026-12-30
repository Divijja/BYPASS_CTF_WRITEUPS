import re, json

html = open('The_Broken_Compass.html', encoding='utf-8').read()
D = json.loads(re.search(r'id="puzzle-data"[^>]*>(.*?)</script>', html, re.S)[1])
DIRS = [(-1,0),(0,1),(1,0),(0,-1)]          # N E S W

def turn(p):                                 # rotate a piece 90° clockwise
    h, w, cells = p
    return (w, h, [{**a, 'r': a['c'], 'c': h-1-a['r'],
                    'e': a['e'][3:] + a['e'][:3]} for a in cells])

shapes = []
for p in D['pieces']:
    q, rots = (p['h'], p['w'], p['cells']), []
    for _ in range(4):
        rots.append(q); q = turn(q)
    shapes.append(rots)

board, used, sols = {}, set(), []

def fits(q, R, C):
    h, w, cells = q
    if C < 0 or R+h > 20 or C+w > 20: return False
    for a in cells:
        r, c = R+a['r'], C+a['c']
        if (r, c) in board: return False
        if bool(a.get('mark')) != ((r, c) == (0, 0)): return False
        for i, (dr, dc) in enumerate(DIRS):
            n, e = (r+dr, c+dc), a['e'][i]
            inside = 0 <= n[0] < 20 and 0 <= n[1] < 20
            if inside == (e == 'F'): return False
            if n in board and board[n]['e'][(i+2) % 4] != e: return False
    return True

def search():
    if len(used) == 7:
        sols.append(dict(board)); return
    r, c = next((r, c) for r in range(20) for c in range(20) if (r, c) not in board)
    for i in range(7):
        if i in used: continue
        for q in shapes[i]:
            C = c - min(a['c'] for a in q[2] if a['r'] == 0)
            if not fits(q, r, C): continue
            keys = [(r+a['r'], C+a['c']) for a in q[2]]
            board.update(zip(keys, q[2])); used.add(i)
            search()
            used.remove(i)
            for k in keys: del board[k]

search()
assert len(sols) == 1

def rot(p, k):                               # rotate a board position k quarter-turns CW
    r, c = p
    for _ in range(k % 4): r, c = c, 19-r
    return r, c

g = {p: a['s'] for p, a in sols[0].items()}
for p, v in list(g.items()):
    if v == '?':
        g[p] = 'X' if 'O' in [g[rot(p, k)] for k in range(4)] else 'O'
for p in g:
    assert [g[rot(p, k)] for k in range(4)].count('O') == 1
holes = [p for p, v in g.items() if v == 'O']

snake = [(r, c if r % 2 == 0 else 19-c) for r in range(20) for c in range(20)]
cols  = [(19-j if i % 2 == 0 else j, 19-i) for i in range(20) for j in range(20)]
spiral = []
for q in range(10):
    b = 19-q
    spiral += [(q,c) for c in range(q,b+1)] + [(r,b) for r in range(q+1,b+1)] \
            + [(b,c) for c in range(b-1,q-1,-1)] + [(r,q) for r in range(b-1,q,-1)]

for n, (order, path) in enumerate([([1,2,3,0], snake), ([3,0,1,2], cols), ([2,1,0,3], spiral)]):
    text = ''
    for k in order:
        vis = {rot(p, k) for p in holes}
        text += ''.join(D['grids'][n][r][c] for r, c in path if (r, c) in vis)
    print(n+1, text.replace('·', ' ').split('#')[0], '\n')
