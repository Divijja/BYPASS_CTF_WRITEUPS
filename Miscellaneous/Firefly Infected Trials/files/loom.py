"""Record 1, first case (Reversible Loom): try 256 rules and 47 rotations, then rewind."""
from t0 import *

show(1, 0)                      # opens record 1 with the dispatch and saves rec01.json
x = data(1, 0)
W = x['width']
M = (1 << W) - 1

def rotl(v, k):
    return ((v << k) | (v >> (W - k))) & M

def F(b, rule):
    left, right = rotl(b, 1), rotl(b, W - 1)   # bit i sees bits i-1 and i+1
    out = 0
    for n in range(8):
        if rule >> n & 1:
            out |= ((left if n & 4 else ~left) & (b if n & 2 else ~b)
                    & (right if n & 1 else ~right))
    return out & M

def forward(a, b, rule, steps):
    for _ in range(steps):
        a, b = b, a ^ F(b, rule)
    return a, b

found = []
for rule in range(256):
    states = [(forward(*c['initial'], rule, c['steps']), c['exported']) for c in x['calibration']]
    for k in range(W):
        if all(rotl(a, k) == e[0] and rotl(b, k) == e[1] for (a, b), e in states):
            found.append((rule, k))
assert len(found) == 1, found
rule, k = found[0]
a, b = (rotl(v, (W - k) % W) for v in x['exported_terminal'])
for _ in range(x['main_steps']):
    a, b = b ^ F(a, rule), a
open('ans01.txt', 'w').write(f'{rule},{k},{a},{b}')
print(rule, k, a, b)
