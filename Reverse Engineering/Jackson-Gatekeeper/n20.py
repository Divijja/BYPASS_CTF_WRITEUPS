from lib import *
E=load(20,open('a19').read())['observations.json'];F=E['assembly']
sc,order,masks=max((sum(c.most_common(1)[0][1] for c in cs),o,[c.most_common(1)[0][0] for c in cs]) for o in itertools.permutations(range(4)) for cs in [[collections.Counter(p[k]^l[o[k]] for l,p in F) for k in range(4)]])
print(sc,len(F),order,masks)
def un(w):
    r=[0]*4
    for k in range(4): r[order[k]]=w[k]^masks[k]
    return r
T=[(a,[un(w) for w in ins],b) for a,ins,b in E['traces']];P=[un(w) for w in E['program']]
ops=sorted({i[0] for t in T for i in t[1]}|{i[0] for i in P});print(ops)
def f(n,r,a,b,c,br,cr,inv=False):
    x=r[b] if br else b;y=r[c] if cr else c
    if n=='XOR': r[a]^=x^y
    elif n=='ADD': r[a]=(r[a]+(y-x if inv else x-y))&255
    elif n=='ROL':
        k=r[b]&7
        if inv:k=(8-k)%8
        r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    else: r[a],r[b]=r[b],r[a]
for br,cr in itertools.product((1,0),repeat=2):
    for p in itertools.permutations(['XOR','ADD','ROL','SWAP'],len(ops)):
        M=dict(zip(ops,p));ok=True
        for bf,ins,out in T:
            r=bf[:]
            for o,a,b,c in ins: f(M[o],r,a,b,c,br,cr)
            if r!=out: ok=False;break
        if not ok: continue
        r=E['terminal'];r=json.loads(r) if isinstance(r,str) else r[:]
        for o,a,b,c in reversed(P): f(M[o],r,a,b,c,br,cr,True)
        w=bytes(r).hex();g=hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256'];print(M,br,cr,g)
        if g: open('a20','w').write(w);show(21,w)
