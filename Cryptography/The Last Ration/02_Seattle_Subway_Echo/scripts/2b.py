import sys;sys.path.insert(0,'.')
from el import *
from la import *
import random,itertools
from collections import Counter
A,B=load(2)
c=A['observations'][0]['json'];cap=A['observations'][1]['json'];p=c['modulus'];al=cap['alphabet']
pc=Counter()
for l in c['channel_labels']:
    if sorted(l['canonical'])==sorted(l['exported']) and len(set(l['canonical']))==6:pc[tuple(l['canonical'].index(v) for v in l['exported'])]+=1
print(pc.most_common(3));perm=pc.most_common(1)[0][0]
can=lambda o:[o[perm.index(i)] for i in range(6)]
S=[(s['id'],s['stimulus'],can(s['exported'])) for s in c['samples']]
random.seed(1);best=None
while True:
    t=random.sample(S,7);W=[solve([s[1]+[1] for s in t],[s[2][k] for s in t],p) for k in range(6)]
    if any(w[0] is None or w[1] for w in W):continue
    W=[w[0] for w in W];f=lambda x:[(sum(a*b for a,b in zip(w,x+[1])))%p for w in W]
    bad=[s[0] for s in S if f(s[1])!=s[2]]
    if len(bad)<=9:break
print(len(bad));prev=cap['initial_feedback'];out=''
for b in cap['blocks']:
    y=can(b);z,N=solve([w[:6] for w in W],[v-w[6] for v,w in zip(y,W)],p);assert not N
    out+=''.join(al[(u-v)%p] for u,v in zip(z,prev));prev=y
print(out,zlib.crc32(out.encode())==cap['crc32']);a1=out+'|'+','.join(sorted(bad))
e=B['observations'][0]['json'];T=e['transmitted_bits'];n=len(T);L0=e['partial_lengths'];miss=sorted(k for k,v in L0.items() if v is None)
idx=[i for l in range(4) for i in range(l,n,4)]
def bursts(w):return [(s,k) for k in e['burst_lengths'] for s in range(w[0],w[1]-k+1)]
sol=set()
for pr in set(itertools.permutations(e['erased_length_multiset'])):
    L={**L0,**dict(zip(miss,pr))};code={};v=0;pl=0
    for l,ch in sorted((l,ch) for ch,l in L.items()):
        v<<=l-pl;pl=l;code[format(v,f'0{l}b')]=ch;v+=1
    for b1 in bursts(e['burst_windows'][0]):
        for b2 in bursts(e['burst_windows'][1]):
            t=list(T)
            for s,k in(b1,b2):
                for i in range(s,s+k):t[i]='10'[int(t[i])]
            r=['']*n
            for i,b in zip(idx,t):r[i]=b
            o='';cur=''
            for b in r:
                cur+=b
                if cur in code:o+=code[cur];cur=''
                elif len(cur)>9:break
            if not cur and len(o)==e['plaintext_length'] and zlib.crc32(o.encode())==e['crc32']:
                sol.add(f'{o}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|'+','.join(f'{m}:{q}' for m,q in zip(miss,pr)))
print(sol);a2,=sol
json.dump([a1,a2],open('a2.json','w'));print(unlock(3,[a1,a2]) is not None);show(3)
