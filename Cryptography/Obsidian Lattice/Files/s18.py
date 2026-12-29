from chain import *; from util import *
A,B=load(18)['cryptograms']
o=obs(A);c=o['calibration.json'];P=o['program.json']
names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
ops=sorted({i[0] for t in c['compound_traces'] for i in t['instructions']}|{i[0] for i in P['instructions']});assert len(ops)==7
def step(r,n,a,b,inv=False):
    if n=='XOR': r[a]^=b&255
    elif n=='ADD': r[a]=(r[a]+(-b if inv else b))&255
    elif n=='ROL':
        k=(-b if inv else b)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': r[a],r[b]=r[b],r[a]
    elif n=='MIX': r[a]=(r[a]+(-r[b] if inv else r[b]))&255
    elif n=='MUL':
        m=(b|1)&255;r[a]=(r[a]*(pow(m,-1,256) if inv else m))&255
    else: r[a]^=r[b]
T=[(bytes.fromhex(t['before']),t['instructions'],bytes.fromhex(t['exported_after'])) for t in c['compound_traces']]
exp=[bytes(t[2][s] for t in T) for s in range(20)]
for perm7 in itertools.permutations(names):
    f=dict(zip(ops,perm7));states=[]
    for bef,ins,_ in T[:6]:
        r=list(bef)
        for o_,a,b in ins: step(r,f[o_],a,b)
        states.append(r)
    cols=[bytes(s[i] for s in states) for i in range(20)]
    if sorted(cols)!=sorted(e[:6] for e in exp): continue
    states=[]
    for bef,ins,_ in T:
        r=list(bef)
        for o_,a,b in ins: step(r,f[o_],a,b)
        states.append(r)
    cols=[bytes(s[i] for s in states) for i in range(20)]
    if sorted(cols)==sorted(exp): break
perm=[cols.index(e) for e in exp]
fin=bytes.fromhex(P['exported_terminal']);r=[0]*20
for s,i in enumerate(perm): r[i]=fin[s]
for o_,a,b in reversed(P['instructions']): step(r,f[o_],a,b,True)
a1=bytes(r).hex()+'|'+','.join(map(str,perm))+'|'+','.join(f'{k}:{f[k]}' for k in ops);print(a1)
o=obs(B)['partition.json'];best=None
for c_ in itertools.combinations(range(1,22),10):
    L={0,*c_}
    if all(len(L&set(q['vertices']))==q['left_count'] for q in o['quotas']):
        k=(sum(w for u,v,w in o['edges'] if (u in L)!=(v in L)),[0,*c_])
        if best is None or k<best: best=k
a2=f'{best[0]}|'+','.join(map(str,best[1]));print(a2)
submit(18,[a1,a2])
