from lib import *
import itertools,random
c=load(12);d=ob(c[0]);t=d['transmitted_bits'];n=len(t)
miss=sorted(k for k,v in d['partial_lengths'].items() if v is None)
order=[i for l in range(4) for i in range(l,n,4)]
def cands(w):
    a,b=w
    return [(s,L) for L in d['burst_lengths'] for s in range(a,b-L+1)]
sols=[]
tables=[]
for perm in set(itertools.permutations(d['erased_length_multiset'])):
    L=dict(d['partial_lengths']);L.update(zip(miss,perm))
    if sum(2**-v for v in L.values())>1:continue
    code=0;prev=0;tab={}
    for l,ch in sorted((l,ch) for ch,l in L.items()):
        code<<=l-prev;tab[(l,code)]=ch;code+=1;prev=l
    tables.append((perm,tab))
base=[int(ch) for ch in t];w=d['burst_windows']
for f1 in cands(w[0]):
  for f2 in cands(w[1]):
    tx=base[:]
    for s,L in (f1,f2):
        for i in range(s,s+L):tx[i]^=1
    bits=[0]*n
    for pos,i in enumerate(order):bits[i]=tx[pos]
    for perm,tab in tables:
        out='';code=0;l=0
        for bt in bits:
            code=code*2+bt;l+=1
            ch=tab.get((l,code))
            if ch:out+=ch;code=0;l=0
            elif l>9:break
        if l==0 and len(out)==d['plaintext_length'] and zlib.crc32(out.encode())==d['crc32']:sols.append((out,f1,f2,perm))
print(sols)
out,f1,f2,perm=sols[0]
a=f"{out}|{f1[0]}:{f1[1]},{f2[0]}:{f2[1]}|"+','.join(f'{k}:{v}' for k,v in zip(miss,perm))
P=0x11b
def mul(a,b):
    r=0
    while b:
        if b&1:r^=a
        a<<=1
        if a&256:a^=P
        b>>=1
    return r
T=[[mul(a,b) for b in range(256)] for a in range(256)];I=[0]+[T[a].index(1) for a in range(1,256)]
def solve(A):
    r=[a[:] for a in A];m=len(r[0])-1
    for col in range(m):
        p=next((i for i in range(col,len(r)) if r[i][col]),None)
        if p is None:return None
        r[col],r[p]=r[p],r[col];v=I[r[col][col]];r[col]=[T[v][x] for x in r[col]]
        for i in range(len(r)):
            if i!=col and r[i][col]:
                f=r[i][col];r[i]=[x^T[f][y] for x,y in zip(r[i],r[col])]
    return [r[i][m] for i in range(m)]
def ev(w,x):
    v=w[7]
    for p,q in zip(w,x):v^=T[p][q]
    return v
s=ob(c[1]);pr=s['probes'];random.seed(0);W=[];nb=0
for o in range(7):
    while True:
        w=solve([x+[1,y[o]] for x,y in random.sample(pr,8)])
        if w:
            bad=sum(ev(w,x)!=y[o] for x,y in pr)
            if bad<=11:break
    W.append(w);nb+=bad
print('bad',nb)
tg=s['target'];print(tg[:2])
blocks=tg if isinstance(tg[0],list) else [tg]
o=b''.join(bytes(solve([W[r][:7]+[y[r]^W[r][7]] for r in range(7)])) for y in blocks)
b=o.rstrip(b'\0').decode();print(a,b,hashlib.sha256(b.encode()).hexdigest()==s['answer_sha256'])
nxt(12,a,b)
