from chain import *
import itertools,collections
B=rec(6)
j=B[0]['observations'][0]['json'];pr=j['probes'];res=None
for p in range(5,11):
    for a in range(251):
        k=[];bad=0
        for r in range(p):
            v=[(c[i]-m[i]-a*c[i-1])%251 for m,c in pr for i in range(1,len(c)) if i%p==r]
            x,n=collections.Counter(v).most_common(1)[0];k.append(x);bad+=len(v)-n
        if res is None or bad<res[0]:res=(bad,p,a,k)
bad,p,a,k=res;print(bad,p,a,k)
iv=collections.Counter((c[0]-m[0]-k[0])*pow(a,-1,251)%251 for m,c in pr).most_common(1)[0][0]
prev=iv;out=''
for i,c in enumerate(j['target']):
    out+=chr((c-k[i%p]-a*prev)%251);prev=c
a1=out;print(out,hashlib.sha256(out.encode()).hexdigest()==j['answer_sha256'])
j=B[1]['observations'][0]['json'];tx=j['transmitted_bits'];n=len(tx);pl=j['partial_lengths'];miss=sorted(c for c in pl if pl[c] is None);sols=[]
ws=j['burst_windows'];print(j['burst_lengths'],miss)
def bursts(w):return [(s,l) for l in (2,3,4) for s in range(w[0],w[1]-l+1)]
def flip(b,s,l):
    for i in range(s,s+l):b[i]^=1
for perm in itertools.permutations(j['erased_length_multiset']):
    L=dict(pl);L.update(zip(miss,perm));code=0;prevl=0;tab={}
    for ch in sorted(L,key=lambda c:(L[c],c)):
        code<<=L[ch]-prevl;tab[format(code,f'0{L[ch]}b')]=ch;code+=1;prevl=L[ch]
    for x in bursts(ws[0]):
        for y in bursts(ws[1]):
            b=[int(c) for c in tx];flip(b,*x);flip(b,*y)
            d=[0]*n;pos=0
            for lane in range(4):
                for i in range(lane,n,4):d[i]=b[pos];pos+=1
            s=''.join(map(str,d));o='';cur=''
            for ch in s:
                cur+=ch
                if cur in tab:o+=tab[cur];cur=''
                elif len(cur)>8:break
            if not cur and len(o)==j['plaintext_length'] and zlib.crc32(o.encode())==j['crc32']:
                sols.append(f'{o}|{x[0]}:{x[1]},{y[0]}:{y[1]}|'+','.join(f'{c}:{L[c]}' for c in miss))
print(sols);a2=sols[0]
save(6,[a1,a2]);show(rec(7),700)
