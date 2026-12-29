import json,itertools
exec(open('s.py').read())
x=json.loads(dec(nb['pages'][0],tok));E={e['name']:e['json'] for e in x['evidence']}
C=E['calibration.json']['compound_traces'];pr=E['program.json']
names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
ops=sorted({i[0] for t in C for i in t['instructions']}|{i[0] for i in pr['instructions']})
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
sols=[]
for p in itertools.permutations(names):
    M=dict(zip(ops,p));cand=[set(range(20)) for _ in range(20)]
    for t in C:
        r=list(bytes.fromhex(t['before']))
        for o,a,b in t['instructions']: f(M[o],r,a,b)
        out=bytes.fromhex(t['exported_after'])
        for i in range(20): cand[i]={j for j in cand[i] if r[j]==out[i]}
        if not all(cand): break
    if all(cand): sols.append((M,cand))
print(len(sols))
(M,c),=sols; assert all(len(s)==1 for s in c); perm=[min(s) for s in c]; assert len(set(perm))==20
r=[0]*20
for i,v in enumerate(bytes.fromhex(pr['exported_terminal'])): r[perm[i]]=v
for o,a,b in reversed(pr['instructions']): f(M[o],r,a,b,True)
a1=bytes(r).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f'{o}:{M[o]}' for o in ops)
print(a1);open('a1','w').write(a1)
y=dec(nb['pages'][1],a1);open('p2.txt','w').write(y);print(len(y));print(y[:2500])
