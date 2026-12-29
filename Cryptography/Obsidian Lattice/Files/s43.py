from chain import *; from util import *
import zlib
A,B=load(43)['cryptograms']
def gm(a,b):
    r=0
    while b:
        if b&1: r^=a
        a<<=1
        if a&256: a^=0x11b
        b>>=1
    return r
MT=[[gm(a,b) for b in range(256)] for a in range(256)];IV=[0]+[MT[a].index(1) for a in range(1,256)]
def gsolve(M,v):
    n=len(M[0]);A_=[r[:]+[x] for r,x in zip(M,v)];piv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(A_)) if A_[i][c]),None)
        if k is None: return None
        A_[r],A_[k]=A_[k],A_[r];iv=IV[A_[r][c]];A_[r]=[MT[iv][x] for x in A_[r]]
        for i in range(len(A_)):
            if i!=r and A_[i][c]:
                f=A_[i][c];A_[i]=[a^MT[f][b] for a,b in zip(A_[i],A_[r])]
        r+=1
    return [A_[i][n] for i in range(n)]
def dot(a,b):
    r=0
    for x,y in zip(a,b): r^=MT[x][y]
    return r
o=obs(A)['observations.json'];P=o['probes'];rows=[x+[1] for x,y in P];W=[]
for j in range(7):
    v=[y[j] for x,y in P]
    while True:
        S=random.sample(range(len(P)),8);c=gsolve([rows[i] for i in S],[v[i] for i in S])
        if c and sum(dot(r,c)!=t for r,t in zip(rows,v))<=11: break
    W.append(c)
out=b''
for t in o['target']: out+=bytes(gsolve([w[:7] for w in W],[t[j]^W[j][7] for j in range(7)]))
a1=out.rstrip(b'\0').decode();print(a1,sha(a1)==o['answer_sha256'])
o=obs(B)['telegraph.json'];PL=o['partial_lengths'];miss=sorted(k for k,v in PL.items() if v is None);bits=o['transmitted_bits'];N=len(bits);L=o['lanes']
idx=[i for l in range(L) for i in range(l,N,L)]
books=[]
for p in set(itertools.permutations(o['erased_length_multiset'])):
    le=dict(PL);le.update(zip(miss,p));code=0;prev=0;D={}
    for l,ch in sorted((l,ch) for ch,l in le.items()):
        code<<=l-prev;prev=l;D[format(code,f'0{l}b')]=ch;code+=1
    books.append((D,dict(zip(miss,p))))
def bursts(w): return [(s,l) for l in o['burst_lengths'] for s in range(w[0],w[1]-l+1)]
B0,B1=map(bursts,o['burst_windows']);found=[]
base=[int(c) for c in bits]
for x in B0:
    for y in B1:
        t=base[:]
        for s,l in (x,y):
            for i in range(s,s+l): t[i]^=1
        d=['']*N
        for pos,i in enumerate(idx): d[i]='01'[t[pos]]
        d=''.join(d)
        for D,lm in books:
            cur='';msg=[]
            for ch in d:
                cur+=ch
                if cur in D:
                    msg.append(D[cur]);cur=''
                    if len(msg)>o['plaintext_length']: break
                elif len(cur)>9: break
            else:
                if not cur and len(msg)==o['plaintext_length']:
                    m=''.join(msg)
                    if zlib.crc32(m.encode())==o['crc32']: found.append(f"{m}|{x[0]}:{x[1]},{y[0]}:{y[1]}|"+','.join(f'{k}:{lm[k]}' for k in miss))
print(found);a2=found[0]
submit(43,[a1,a2])
