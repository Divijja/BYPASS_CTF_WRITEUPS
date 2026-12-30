from t0 import *
import random
x=data(14);tab={(s,i):(o,n) for s,i,o,n in x['probes']}
s=0;seq=''
for o in x['target']:
    i=next(i for i in range(4) if tab[(s,i)][0]==o);seq+=str(i);s=tab[(s,i)][1]
assert hashlib.sha256(seq.encode()).hexdigest()==x['answer_sha256'],seq
obs={o['name']:o.get('json',o) for o in cases(14)[1]['observations']}
T=obs['binary-calibration.json']['traces'];random.seed(0);print(len(T),list(obs))
models=[]
for b in range(20):
    rows=[(a|1<<20,o>>b&1) for a,o in T]
    for it in range(20000):
        try:sol,null=gf2(21,random.sample(rows,24))
        except ValueError:continue
        if null:continue
        bad=sum((bin(sol&m).count('1')&1)!=v for m,v in rows)
        if bad<len(T)*0.15:models.append(sol);break
    else:raise SystemExit('fail')
    print(bad,end=' ')
res=[]
for c in obs['binary-calibration.json']['capture']:
    sol,null=gf2(20,[(m&0xfffff,(c>>b&1)^(m>>20&1)) for b,m in enumerate(models)]);assert not null
    res.append(f'{sol:05x}')
answer(14,[seq,','.join(res)])
