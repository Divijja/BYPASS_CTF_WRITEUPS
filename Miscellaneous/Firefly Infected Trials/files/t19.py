from t0 import *
import random,itertools
x=data(19);ex=x['examples'];print(len(ex),[k for k in x])
mon=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i,j in itertools.combinations(range(8),2)]
def feat(a):return sum(1<<k for k,m in enumerate(mon) if a&m==m)
random.seed(0);models=[]
for b in range(8):
    rows=[(feat(a),o>>b&1) for a,o in ex]
    for it in range(50000):
        try:sol,null=gf2(37,random.sample(rows,42))
        except ValueError:continue
        if null:continue
        bad=sum((bin(sol&m).count('1')&1)!=v for m,v in rows)
        if bad<=len(ex)*0.12:models.append(sol);print(b,bad,it);break
    else:raise SystemExit('fail')
T=[sum((bin(models[b]&feat(a)).count('1')&1)<<b for b in range(8)) for a in range(256)]
assert len(set(T))==256
mk=[k for k in x if k in('message','ciphertext','recorded','encrypted','target')]
inv={v:i for i,v in enumerate(T)}
msg=x[mk[0]];msg=bytes.fromhex(msg) if isinstance(msg,str) else bytes(msg)
a1=bytes(inv[c] for c in msg).decode()+'|'+bytes(T).hex()
y=data(19,1);P=y['probes'];n=len(P);pi=[];mask=0
for i in range(32):
    s=sorted((sum((b>>i&1)==(a>>j&1)^m for a,b in P),j,m) for j in range(32) for m in(0,1));pi.append(s[-1][1]);mask|=s[-1][2]<<i
assert len(set(pi))==32
tk=[k for k in y if k!='probes'];print(tk)
a2=b''.join(sum(((t^mask)>>i&1)<<pi[i] for i in range(32)).to_bytes(4,'little') for t in y['target']).rstrip(b'\0').decode()
answer(19,[a1,a2])
