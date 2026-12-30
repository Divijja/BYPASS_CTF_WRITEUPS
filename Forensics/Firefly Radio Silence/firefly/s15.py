from chain import *
import numpy as np
B=rec(15)
j=B[0]['observations'][0]['json'];pr=j['probes']
perm=[];mask=0
for o in range(32):
    sc=sorted(((sum(((x>>i)&1)^s==((y>>o)&1) for x,y in pr),i,s) for i in range(32) for s in (0,1)),reverse=True)
    assert sc[0][0]>sc[1][0];perm.append(sc[0][1]);mask|=sc[0][2]<<o
assert len(set(perm))==32
print([k for k in j],len(pr))
tg=j['target'];by=b''
for y in tg:
    x=0
    for o in range(32):x|=(((y^mask)>>o)&1)<<perm[o]
    by+=x.to_bytes(4,'little')
a1=by.rstrip(b'\0').decode();print(a1)
if 'answer_sha256' in j:print('sha',hashlib.sha256(a1.encode()).hexdigest()==j['answer_sha256'])
j=B[1]['observations'][0]['json'];al=j['alphabet'];p=np.array(j['pilot'],float);L=len(p)//32
print([k for k in j],len(p),len(p)%32,L)
tg=np.array(j['recording'],float);print(len(tg),len(tg)%L)
T=p[:L*32].reshape(32,L);S=tg.reshape(-1,L)
C=(S/np.linalg.norm(S,axis=1)[:,None])@(T/np.linalg.norm(T,axis=1)[:,None]).T
a2=''.join(al[i] for i in C.argmax(1));print(a2,C.max(1).min(),np.sort(C,axis=1)[:,-2].max())
if 'answer_sha256' in j:print('sha',hashlib.sha256(a2.encode()).hexdigest()==j['answer_sha256'])
print(np.round(C.max(1),2).tolist())
print(B[1]['specification'])
for L2 in (80,97):
  for N in (L2,128,L2*2):
    n=np.arange(L2)
    best=[]
    for s in range(32):
        seg=p[s*L2:(s+1)*L2] if L2==97 else p[:L2]
        sc=max((abs(np.dot(seg,np.exp(-2j*np.pi*(14*n+sl*n*n/(2*L2))/N)))/np.linalg.norm(seg)/L2**.5,sl) for sl in range(-16,17))
        best.append((round(float(sc[0]),2),sc[1]))
    print(L2,N,best)
print(p[:100].astype(int).tolist())
