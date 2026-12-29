import random, json, math, sys, time
from flint import fmpz_mat, nmod_mat
rng = random.Random(1)
N,C,K,M = 38,6,13,144
def profile():
    z = [rng.randrange(-2,3) for _ in range(6)]
    return z + [z[i]*z[(i+1)%6] for i in range(6)] + [z[0]*z[2]*z[4]]
H = [profile() for _ in range(M)]
q = 8191
S = [[rng.randrange(q) for _ in range(C)] for _ in range(N)]
E = [[rng.randrange(q) for _ in range(C)] for _ in range(K)]
rows=[]
for t in range(12, M):  # 132 rows
    a=[rng.randrange(q) for _ in range(N)]
    g=rng.randrange(1,q)
    b=[(sum(a[i]*S[i][j] for i in range(N)) + g*sum(H[t][k]*E[k][j] for k in range(K)))%q for j in range(C)]
    rows.append((t,g,a,b))
json.dump({"q":q,"rows":rows,"H":[H[t] for t,_,_,_ in rows],"S":S,"E":E}, open("sim.json","w"))
