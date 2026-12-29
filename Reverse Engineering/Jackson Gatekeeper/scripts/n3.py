from lib import *
E=load(3,open('a2').read())
F=E['assembler-fixtures.json']['fixtures']
best=max(((sum(c.most_common(1)[0][1] for c in cs),o,[c.most_common(1)[0][0] for c in cs]) for o in itertools.permutations(range(3)) for cs in [[collections.Counter(bytes.fromhex(f['packed'])[k]^f['logical'][o[k]] for f in F) for k in range(3)]]))
sc,order,masks=best;print(sc,order,masks)
def unpack(b):
    out=[]
    for i in range(0,len(b),3):
        r=[0]*3
        for k in range(3): r[order[k]]=b[i+k]^masks[k]
        out.append(r)
    return out
T=E['compound-traces.json']['traces']
C=[(bytes.fromhex(t['before']),unpack(bytes.fromhex(t['packed_stream'])),bytes.fromhex(t['exported_after'])) for t in T]
pb=E['program.bin'];pb=base64.b64decode(pb if isinstance(pb,str) else pb['base64']);P=unpack(pb)
exec(open('n1.py').read().split("names=")[0].replace(open('n1.py').read(),'')) if False else None
names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def f(n,r,a,b,inv=False):
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]+(-b if inv else b))&255
    elif n=='ROL':
        k=b%8
        if inv:k=(8-k)%8
        r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': r[a],r[b]=r[b],r[a]
    elif n=='MIX': r[a]=(r[a]+(-r[b] if inv else r[b]))&255
    elif n=='MUL': r[a]=(r[a]*(pow(b|1,-1,256) if inv else b|1))&255
    else: r[a]^=r[b]
ops=sorted({i[0] for c in C for i in c[1]}|{i[0] for i in P});print(ops)
N=16;sols=[]
for p in itertools.permutations(names):
    M=dict(zip(ops,p));cand=[set(range(N)) for _ in range(N)]
    for bf,ins,o in C:
        r=list(bf)
        for op,a,b in ins: f(M[op],r,a,b)
        for i in range(N): cand[i]={j for j in cand[i] if r[j]==o[i]}
        if not all(cand):break
    if all(cand): sols.append((M,cand))
print(len(sols));(M,c),=sols;assert all(len(s)==1 for s in c);perm=[min(s) for s in c]
r=[0]*N
for i,v in enumerate(bytes.fromhex(E['terminal.json']['exported'])): r[perm[i]]=v
for op,a,b in reversed(P): f(M[op],r,a,b,True)
j=lambda l:','.join(map(str,l))
a3=bytes(r).hex()+'|'+j(order)+'|'+j(masks)+'|'+j(perm)+'|'+','.join(f'{o}:{M[o]}' for o in ops)
print(a3);open('a3','w').write(a3);show(4,a3)
