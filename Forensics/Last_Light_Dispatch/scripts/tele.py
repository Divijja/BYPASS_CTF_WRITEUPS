import itertools,zlib
def tele(e):
    T=e['transmitted_bits'];n=len(T);L0=e['partial_lengths'];miss=sorted(k for k,v in L0.items() if v is None)
    nl=e.get('lanes',4);idx=[i for l in range(nl) for i in range(l,n,nl)]
    def bursts(w):return [(s,k) for k in e['burst_lengths'] for s in range(w[0],w[1]-k+1)]
    sol=set()
    for pr in set(itertools.permutations(e['erased_length_multiset'])):
        L={**L0,**dict(zip(miss,pr))};code={};v=0;pl=0
        for l,ch in sorted((l,ch) for ch,l in L.items()):
            v<<=l-pl;pl=l;code[format(v,f'0{l}b')]=ch;v+=1
        mx=max(L.values())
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
                    elif len(cur)>mx:break
                if not cur and len(o)==e['plaintext_length'] and zlib.crc32(o.encode())==e['crc32']:
                    sol.add(f'{o}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|'+','.join(f'{m}:{q}' for m,q in zip(miss,pr)))
    return sol
