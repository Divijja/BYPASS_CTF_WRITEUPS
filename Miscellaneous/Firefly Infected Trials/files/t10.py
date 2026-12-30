from t0 import *
import itertools
x=data(10);fields=[];masks=[]
for k in range(4):
    n,f,m=max((sum(p[k]==l[f]^m for l,p in x['assembly']),f,m) for f in range(4) for m in range(256))
    print(n,f,m,end='; ');fields.append(f);masks.append(m)
def un(q):
    l=[0]*4
    for k in range(4):l[fields[k]]=q[k]^masks[k]
    return l
T=[(a,[un(i) for i in p],b) for a,p,b in x['traces']];prog=[un(i) for i in x['program']]
ops=sorted({i[0] for t in T for i in t[1]}|{i[0] for i in prog});print(ops)
def run(r,p,m,inv=False):
    r=list(r)
    for o,a,b,c in (p[::-1] if inv else p):
        k=m[o]
        if k==0:r[a]^=r[b]^r[c]
        elif k==1:r[a]=(r[a]+(r[c]-r[b] if inv else r[b]-r[c]))&255
        elif k==2:
            s=r[b]&7
            if inv:s=-s%8
            r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        else:r[a],r[b]=r[b],r[a]
    return r
S=[dict(zip(ops,p)) for p in itertools.permutations(range(4))]
S=[m for m in S if all(run(a,p,m)==list(b) for a,p,b in T)]
print(len(S))
res={bytes(run(x['terminal'],prog,m,True)).hex() for m in S}
a1=[h for h in res if x['answer_sha256'] in(hashlib.sha256(h.encode()).hexdigest(),hashlib.sha256(bytes.fromhex(h)).hexdigest())][0]
obs={o['name']:o['json'] for o in cases(10)[1]['observations']}
tr=obs['codebook-calibration.json']['training'];cap=obs['capture.json']
def enc(v):
    d=[v>>3&1,v>>2&1,v>>1&1,v&1];c=[0]*8
    c[3],c[5],c[6],c[7]=d
    c[1]=c[3]^c[5]^c[7];c[2]=c[3]^c[6]^c[7];c[4]=c[5]^c[6]^c[7]
    return c[1:]
perm=[];pol=[]
for j in range(7):
    s=sorted((sum(enc(v)[i]^p==o[j] for v,o in tr),i,p) for i in range(7) for p in (0,1))
    print(s[-1][0],s[-2][0],len(tr),end='; ');perm.append(s[-1][1]);pol.append(s[-1][2])
assert len(set(perm))==7
bits=cap['bits'];W=cap['word_count'];planes=[bits[i*W:(i+1)*W] for i in range(7)]
print(cap['planes'])
found=[]
for order in itertools.permutations(range(7)):
    nib=[]
    for w in range(W):
        c=[0]*8
        for q,j in enumerate(order):c[perm[j]+1]=int(planes[q][w])^pol[j]
        syn=0
        for i in range(1,8):
            if c[i]:syn^=i
        if syn:c[syn]^=1
        nib.append(c[3]*8+c[5]*4+c[6]*2+c[7])
    by=bytes(nib[i]*16+nib[i+1] for i in range(0,W,2))
    if zlib.crc32(by[:-4]).to_bytes(4,'big')==by[-4:]:found.append((order,by[:-4]));break
print(found)
a2=f"{found[0][1].decode()}|{','.join(map(str,perm))}|{''.join(map(str,pol))}"
answer(10,[a1,a2])
