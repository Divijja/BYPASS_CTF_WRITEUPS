from chain import *; from util import *
import zlib
A,B=load(50)['cryptograms']
j=lambda v:','.join(map(str,v))
o=obs(A);cap=o['capture.json'];cal=o['codebook-calibration.json']
def enc(n):
    d=[(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1];w=[0]*8;w[3],w[5],w[6],w[7]=d
    for p in (1,2,4): w[p]=sum(w[i] for i in range(1,8) if i&p and i!=p)&1
    return w[1:]
perm=[];pol=[]
for k in range(7):
    sc,i,s=max((sum(enc(n)[i]^s==ob[k] for n,ob in cal['training']),i,s) for i in range(7) for s in (0,1));perm.append(i);pol.append(s);print(sc,end=' ')
assert sorted(perm)==list(range(7))
W=cap['word_count'];bits=cap['bits'];tag={t['tag']:t['actual_plane'] for t in cal['plane_tags']}
planes={}
for i,t in enumerate(cap['planes']): planes[tag[t]]=bits[i*W:(i+1)*W]
nib=[]
for t in range(W):
    w=[0]*7
    for k in range(7): w[perm[k]]=int(planes[k][t])^pol[k]
    best=min(range(16),key=lambda n:sum(a!=b_ for a,b_ in zip(enc(n),w)));nib.append(best)
by=bytes(nib[i]*16+nib[i+1] for i in range(0,W,2));print(zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'))
a1=f"{by[:-4].decode()}|{j(perm)}|{''.join(map(str,pol))}";print(a1[:90])
o=obs(B)['observations.json'];p=257;P=o['probes'];T=o['terminal']
def eqs(s): return [s[i:i+9] for i in range(len(s)-9)],[s[i+9] for i in range(len(s)-9)]
rec=None
for comb in itertools.combinations(range(15),2):
    R=[];v=[]
    for i in comb: a,b=eqs(P[i]);R+=a;v+=b
    x=solve(R,v,p)
    if x and sum(all(sum(a*b for a,b in zip(row,x))%p==y for row,y in zip(*eqs(s))) for s in P)>=11: rec=x;break
assert rec[0]
seq=T[:]
iv=pow(rec[0],-1,p)
while len(seq)<120:
    # seq[8] = sum rec[i]*prev[i], prev[0] unknown
    w=seq[:9];seq.insert(0,(w[8]-sum(rec[i]*w[i-1] for i in range(1,9)))*iv%p)
for name,cand in (('first',seq[:9]),('tail',T[:9])):
    a2=','.join(map(str,cand));print(name,a2,sha(a2)==o['answer_sha256'])
    if sha(a2)==o['answer_sha256']: break
submit(50,[a1,a2])
