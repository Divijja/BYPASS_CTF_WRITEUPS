from t0 import *
import itertools
x=data(3);print({k:(str(v)[:100]) for k,v in x.items()})
C=x['compound_traces'];NAMES=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def step(r,name,a,b,inv=False):
    if name=='XOR':r[a]^=b
    elif name=='ADD':r[a]=(r[a]+(-b if inv else b))&255
    elif name=='ROL':
        k=(-b if inv else b)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif name=='SWAP':r[a],r[b]=r[b],r[a]
    elif name=='MIX':r[a]=(r[a]+(-r[b] if inv else r[b]))&255
    elif name=='MUL':
        m=b|1;r[a]=r[a]*(pow(m,-1,256) if inv else m)&255
    else:r[a]^=r[b]
prog=x['instructions'] if 'instructions' in x else cases(3)[0]['observations'][1]['json']
pj=cases(3)[0]['observations'][1]['json'];print(list(pj))
prog=pj['instructions']
term=bytes.fromhex([v for k,v in pj.items() if k!='instructions' and isinstance(v,str)][0])
ops=sorted({i[0] for t in C for i in t['instructions']}|{i[0] for i in prog});print(ops)
every=[i for t in C for i in t['instructions']]+prog
sols=[]
for pm in itertools.permutations(NAMES):
    m=dict(zip(ops,pm))
    if any(m[o] in('SWAP','MIX','XORMIX') and (b>=20 or a==b) for o,a,b in every):continue
    cand=[set(range(20)) for _ in range(20)]
    for t in C:
        r=list(bytes.fromhex(t['before']))
        for o,a,b in t['instructions']:step(r,m[o],a,b)
        e=bytes.fromhex(t['exported_after'])
        for k in range(20):cand[k]&={i for i in range(20) if r[i]==e[k]}
        if not all(cand):break
    else:
        def match(k,used):
            if k==20:yield [];return
            for i in cand[k]-used:
                for rest in match(k+1,used|{i}):yield [i]+rest
        for perm in itertools.islice(match(0,set()),10):sols.append((m,perm))
print(len(sols))
m,perm=sols[0]
r=[0]*20
for k,i in enumerate(perm):r[i]=term[k]
for o,a,b in prog[::-1]:step(r,m[o],a,b,True)
a1=f"{bytes(r).hex()}|{','.join(map(str,perm))}|{','.join(f'{o}:{m[o]}' for o in ops)}"
y=data(3,1);print({k:(str(v)[:200]) for k,v in y.items()},[o['name'] for o in cases(3)[1]['observations']])
open('ans3a','w').write(a1)
