from lib import *
import itertools
G=files(10);O=G[0][1]['telegraph.json'];tb=[int(c) for c in O['transmitted_bits']];n=len(tb)
mis=sorted(c for c,l in O['partial_lengths'].items() if l is None)
idx=[i for l in range(4) for i in range(l,n,4)] # tx pos -> orig pos
B=[[(s,L) for L in O['burst_lengths'] for s in range(a,b-L+1)] for a,b in O['burst_windows']]
sols=set()
for q in set(itertools.permutations(O['erased_length_multiset'])):
    D={**O['partial_lengths'],**dict(zip(mis,q))};c=0;pl=None;cb={}
    for l,ch in sorted((l,ch) for ch,l in D.items()):
        if pl is not None:c=(c+1)<<(l-pl)
        pl=l;cb[(l,c)]=ch
    for x in B[0]:
        for y in B[1]:
            t=tb[:]
            for s,L in(x,y):
                for i in range(s,s+L):t[i]^=1
            o=[0]*n
            for i,v in zip(idx,t):o[i]=v
            m='';l=c=0
            for v in o:
                c=c*2+v;l+=1
                if (l,c) in cb:m+=cb[(l,c)];l=c=0
                elif l>9:break
            if l==0 and len(m)==O['plaintext_length'] and zlib.crc32(m.encode())==O['crc32']:
                sols.add(f'{m}|{x[0]}:{x[1]},{y[0]}:{y[1]}|'+','.join(f'{a}:{b}' for a,b in zip(mis,q)))
print(sols)
O=G[1][1]['observations.json'];p=O['p'];best=(99,)
for (s,i,t),(u,v,w) in itertools.combinations(O['probes'],2):
    X=solvep([[s,i],[u,v]],[[t],[w]],p)
    if X:
        a,b=X[0][0],X[1][0];best=min(best,(sum((a*q[0]+b*q[1]-q[2])%p!=0 for q in O['probes']),a,b))
print(best);_,a,b=best;s=O['terminal'];ia=pow(a,-1,p)
for i in reversed(O['inputs']):s=(s-b*i)*ia%p
print(s,chk(str(s),O))
nxtalt(10,[sorted(sols),[str(s)]])
