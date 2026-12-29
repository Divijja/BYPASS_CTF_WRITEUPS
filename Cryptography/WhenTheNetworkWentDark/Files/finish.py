import json, hashlib, hmac, sys
from flint import nmod_mat
data = json.load(open(sys.argv[1]))
Sat = json.load(open(sys.argv[2]))
caps = data["captures"]
# z strains: vectors with max |entry| <= 2
zs = [v for v in Sat if max(abs(x) for x in v) <= 2]
assert len(zs) == 6, len(zs)
# sanity: products of cyclic neighbours lie in the lattice (some ordering) - check pairwise Hadamard products with entries<=4 are in span
def canonical_strain(values):
    sign = next((1 if v > 0 else -1 for v in values if v), 1)
    return [sign*v for v in values]
strains = [canonical_strain(v) for v in zs]

matrices = []
Hcols = Sat  # 13 basis vectors, length 144 indexed by t
for q, rows in caps:
    rows = sorted(rows)
    n = len(rows)
    M = []
    for t, g, a, b in rows:
        gi = pow(g, -1, q)
        ap = [(x*gi) % q for x in a]; bp = [(y*gi) % q for y in b]
        M.append(ap + [v[t] % q for v in Hcols] + bp)
    Mm = nmod_mat(n, 38+13+6, [x for r in M for x in r], q)
    R, rank = Mm.rref()
    # expect pivots in first 51 columns, and consistent (no pivot in the B columns)
    piv = []
    r_idx = 0
    for i in range(rank):
        piv.append(next(j for j in range(57) if int(R[i, j])))
    assert piv == list(range(51)), (q, piv)
    # solution: x = R[:51, 51:57]
    Sm = [[int(R[i, 51+j]) for j in range(6)] for i in range(38)]
    matrices.append(Sm)
    print("solved prime", q, flush=True)

packed = json.dumps([matrices, sorted(strains)], separators=(",", ":")).encode()
key = hashlib.sha256(b"CORDYCEPS/2\x00" + packed).digest()
nonce_h, ct_h, tag_h = data["transmission"]
nonce = bytes.fromhex(nonce_h); ct = bytes.fromhex(ct_h); tag = bytes.fromhex(tag_h)
calc = hmac.digest(key, b"verify\x00" + nonce + ct, "sha256")
print("tag ok:", hmac.compare_digest(calc, tag))
stream = hashlib.shake_256(b"radio\x00" + key + nonce).digest(len(ct))
print(bytes(a ^ b for a, b in zip(ct, stream)))
