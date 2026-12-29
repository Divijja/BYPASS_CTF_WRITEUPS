from chain import *; from util import *; from vm import *
A,B=load(53)['cryptograms']
o=obs(A);F=o['assembler-fixtures.json']['fixtures'];order=[];mask=[]
for j in range(3):
    c=[(f,m) for f in range(3) for m in range(256) if sum(x['logical'][f]^m==bytes.fromhex(x['packed'])[j] for x in F)>=28];assert len(c)==1,c
    order.append(c[0][0]);mask.append(c[0][1])
def unpack(b):
    out=[]
    for i in range(0,len(b),3):
        l=[0,0,0]
        for j in range(3): l[order[j]]=b[i+j]^mask[j]
        out.append(l)
    return out
T=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in o['compound-traces.json']['traces']]
prog=unpack(base64.b64decode(o['program.bin']))
ops=sorted({i[0] for t in T for i in t[1]}|{i[0] for i in prog});assert len(ops)==7,ops
f,perm=solve_vm(T,ops,16)
init=reverse(f,perm,bytes.fromhex(o['terminal.json']['exported']),prog,16)
j=lambda v:','.join(map(str,v))
a1=f"{init.hex()}|{j(order)}|{j(mask)}|{j(perm)}|"+','.join(f'{k}:{f[k]}' for k in ops);print(a1)
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        a<<=1
        if a&256: a^=0x11b
        b>>=1
    return r
MT=[[gm(a,b) for b in range(256)] for a in range(256)];IV=[0]+[MT[a].index(1) for a in range(1,256)]
def gsolve(M,v):
    n=len(M[0]);A_=[r[:]+[x] for r,x in zip(M,v)];piv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(A_)) if A_[i][c]),None)
        if k is None: return None
        A_[r],A_[k]=A_[k],A_[r];iv=IV[A_[r][c]];A_[r]=[MT[iv][x] for x in A_[r]]
        for i in range(len(A_)):
            if i!=r and A_[i][c]:
                f=A_[i][c];A_[i]=[a^MT[f][b] for a,b in zip(A_[i],A_[r])]
        r+=1
    return [A_[i][n] for i in range(n)]
def dot(a,b):
    r=0
    for x,y in zip(a,b): r^=MT[x][y]
    return r
o=obs(B)['observations.json'];P=o['probes'];rows=[x+[1] for x,y in P];W=[]
for j in range(7):
    v=[y[j] for x,y in P]
    while True:
        S=random.sample(range(len(P)),8);c=gsolve([rows[i] for i in S],[v[i] for i in S])
        if c and sum(dot(r,c)!=t for r,t in zip(rows,v))<=11: break
    W.append(c)
out=b''
for t in o['target']: out+=bytes(gsolve([w[:7] for w in W],[t[j]^W[j][7] for j in range(7)]))
a2=out.rstrip(b'\0').decode();print(a2,sha(a2)==o['answer_sha256'])
submit(53,[a1,a2])
