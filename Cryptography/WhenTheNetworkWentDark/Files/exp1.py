import json, math
from flint import fmpz_mat, nmod_mat
d = json.load(open("sim.json")); q = d["q"]; rows = d["rows"]; H = d["H"]
n = len(rows)
def kernel_lattice(M, w, q):
    # basis of {c in Z^n : c M = 0 mod q}, M is n x w list
    n = len(M)
    # pick pivot rows
    red=[]; P=[]
    for i in range(n):
        v=M[i][:]
        for pc,bv in red:
            if v[pc]:
                f=v[pc]; v=[(x-f*y)%q for x,y in zip(v,bv)]
        nz=next((j for j in range(w) if v[j]),None)
        if nz is not None:
            inv=pow(v[nz],-1,q); v=[(x*inv)%q for x in v]
            red.append((nz,v)); P.append(i)
        if len(P)==w: break
    Qr=[i for i in range(n) if i not in set(P)]
    M1=nmod_mat(w,w,[M[i][j] for i in P for j in range(w)],q).inv()
    order=Qr+P
    pos={t:k for k,t in enumerate(order)}
    B=[]
    for i in Qr:
        coef=nmod_mat(1,w,M[i],q)*M1
        row=[0]*n; row[pos[i]]=1
        for k,p in enumerate(P): row[pos[p]]=(-int(coef[0,k]))%q
        B.append(row)
    for p in P:
        row=[0]*n; row[pos[p]]=q; B.append(row)
    return B, order
MA=[]; MT=[]
for t,g,a,b in rows:
    gi=pow(g,-1,q)
    ap=[(x*gi)%q for x in a]; bp=[(y*gi)%q for y in b]
    MA.append(ap); MT.append(ap+bp)
Hord=None
for name,M,w in (("K_A",MA,38),("K_U",MT,44)):
    B,order=kernel_lattice(M,w,q)
    R=fmpz_mat(B).lll()
    RL=[[int(x) for x in r] for r in R.tolist()]
    Hm=[d["H"][i] for i in order]
    norms=[]; unorms=[]
    for r in RL:
        nr=math.sqrt(sum(x*x for x in r))
        u=[sum(r[t]*Hm[t][k] for t in range(n)) for k in range(13)]
        norms.append(nr); unorms.append(math.sqrt(sum(x*x for x in u)))
    print(name,"norms min/med/max",round(min(norms)),round(sorted(norms)[len(norms)//2]),round(max(norms)))
    print(" |u| min/med/max",round(min(unorms),1),round(sorted(unorms)[len(unorms)//2],1),round(max(unorms),1))
    print(" #u==0:",sum(1 for x in unorms if x==0))
