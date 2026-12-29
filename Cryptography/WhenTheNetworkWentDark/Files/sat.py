import json, math, sys
from flint import fmpz_mat
B = json.load(open(sys.argv[1]))
B.sort(key=lambda r: sum(x*x for x in r))
X = B[:13]
D = 144
def int_kernel(rows, ncols):
    # integer basis of {w in Z^ncols : rows . w = 0}, via LLL on [I | M*rows^T]
    k = len(rows)
    M = 1 << 400
    mat = []
    for j in range(ncols):
        mat.append([1 if i == j else 0 for i in range(ncols)] + [M*rows[r][j] for r in range(k)])
    R = fmpz_mat(mat).lll().tolist()
    ker = [[int(x) for x in r[:ncols]] for r in R if all(int(x) == 0 for x in r[ncols:])]
    return ker
K = int_kernel(X, D)
print("kernel rank", len(K))
Sat = int_kernel(K, D)
print("saturation rank", len(Sat))
Sat = [[int(x) for x in r] for r in fmpz_mat(Sat).lll().tolist()]
for r in Sat:
    print(round(math.sqrt(sum(x*x for x in r)),1), max(abs(x) for x in r), end=" | ")
print()
json.dump(Sat, open(sys.argv[2], "w"))
