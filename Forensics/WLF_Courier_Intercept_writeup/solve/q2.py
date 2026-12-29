exec(open('chain.py').read())
import itertools
d=json.loads(open('page2.json').read())['evidence'][0]['json']
L=d['partial_lengths'];miss=sorted(k for k in L if L[k] is None);tx=d['transmitted_bits'];N=len(tx);lanes=4
def deint(b):
    r=[None]*N;pos=0
    for k in range(4):
        for i in range(k,N,4): r[i]=b[pos];pos+=1
    return ''.join(r)
def flips(w): return [(s,l) for l in (2,3,4) for s in range(w[0],w[1]-l+1)]
def flip(b,s,l): return b[:s]+''.join('1' if c=='0' else '0' for c in b[s:s+l])+b[s+l:]
cands=[(a,b,deint(flip(flip(tx,*a),*b))) for a in flips(d['burst_windows'][0]) for b in flips(d['burst_windows'][1])]
found=set()
for perm in set(itertools.permutations(d['erased_length_multiset'])):
    T=dict(L);T.update(zip(miss,perm))
    if sum(2**-v for v in T.values())>1: continue
    code=0;prev=0;M={}
    for c in sorted(T,key=lambda c:(T[c],c)):
        code<<=T[c]-prev;prev=T[c];M[format(code,'0%db'%prev)]=c;code+=1
    for a,b,raw in cands:
        out=[];cur=''
        for bit in raw:
            cur+=bit
            if cur in M: out.append(M[cur]);cur=''
            elif len(cur)>9: break
        s=''.join(out)
        if not cur and len(s)==d['plaintext_length'] and zlib.crc32(s.encode())==d['crc32']:
            found.add(s+'|%d:%d,%d:%d|'%(*a,*b)+','.join('%s:%d'%(c,T[c]) for c in miss))
print(found);assert len(found)==1
ans=found.pop();open('ans2.txt','w').write(ans);print(page(3,ans))
