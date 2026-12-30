import sys;sys.path.insert(0,'.')
from lib import *;from collections import defaultdict,Counter
h,J=load(5);c=J[0][0]['json'];ex=c['examples']
print(Counter(len(e['utterance'].split()) for e in ex))
print('qmarks',sum('?' in e['gloss'] for e in ex))
pos=Counter()
for e in ex:
    w=e['utterance'].split();g=e['gloss']
    pat=tuple('S' if x.startswith('qu') else 'O' if x.startswith('za') else 'V' for x in w)
    pos[(g[5],pat)]+=1
print(pos)
TS={'present':'um','past':'ak','future':'es'}
order={'present':'SOV','past':'OVS','future':'VSO'}
NF=defaultdict(Counter);VF=defaultdict(Counter)
for e in ex:
    w=e['utterance'].split();g=e['gloss'];t=g[5];r=dict(zip(order[t],w))
    assert r['V'].endswith(TS[t])
    if g[2]!='?':VF[r['V'][:-2]][g[2]]+=1
    if g[0]!='?':NF[r['S'][2:]][(g[0],g[1])]+=1
    else:NF[r['S'][2:]][('?',g[1])]+=1
    if g[3]!='?':NF[r['O'][2:]][(g[3],g[4])]+=1
    else:NF[r['O'][2:]][('?',g[4])]+=1
amb={k:v for k,v in NF.items() if len([x for x in v if x[0]!='?'])>1};print('amb',amb)
print('verbs',{k:dict(v) for k,v in VF.items()})
# noun table
tab=defaultdict(dict)
for f,v in NF.items():
    for (n,num),cnt in v.items():
        if n!='?':tab[n].setdefault(num,set()).add(f)
for n in sorted(tab):print(n,tab[n])
unk=[f for f,v in NF.items() if all(x[0]=='?' for x in v)];print('only-? forms',unk)
inv={}
for n,d in tab.items():
    for num,fs in d.items():
        for f in fs:inv[f]=(n,num)
vinv={k:max(v,key=v.get) for k,v in VF.items()}
ans=[]
for q in c['queries']:
    w=q.split();t=[k for k,s in TS.items() if any(x.endswith(s) and not x.startswith(('qu','za')) for x in w)];assert len(t)==1;t=t[0]
    r=dict(zip(order[t],w));assert r['S'].startswith('qu') and r['O'].startswith('za')
    s=inv[r['S'][2:]];o=inv[r['O'][2:]]
    ans.append('-'.join([s[0],s[1],vinv[r['V'][:-2]],o[0],o[1],t]))
a1='|'.join(ans).lower();print(a1)
import hashlib
o=J[1][0]['json'];a2=quadclocks(o);print(a2,hashlib.sha256(a2.encode()).hexdigest()==o['answer_sha256'])
open('ans5.txt','w').write(a1+'\n'+a2)
