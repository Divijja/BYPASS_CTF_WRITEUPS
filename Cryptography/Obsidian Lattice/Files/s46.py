from chain import *; from util import *
import zlib,numpy as np
A,B=load(46)['cryptograms']
o=obs(A);rc=o['receiver.json']
x=np.frombuffer(base64.b64decode(o['capture.i16']),'<i2').astype(float)
pil=np.frombuffer(base64.b64decode(o['pilot.i16']),'<i2').astype(float)
def bounds(base,p,n):
    d=np.array([base+(1 if k%p==0 else 0) for k in range(1,n+1)]);return np.concatenate([[0],np.cumsum(d)])
tim=[]
for base in rc['base_candidates']:
    for p in rc['extra_period_candidates']:
        b=bounds(base,p,len(pil));n=np.searchsorted(b,len(pil),'right')-1
        e=np.concatenate([np.full(b[i+1]-b[i],(-1)**i*100) for i in range(n)])
        if np.array_equal(e,pil[:len(e)]) or np.array_equal(-e,pil[:len(e)]): tim.append((base,p))
print(tim);base,p=tim[0]
nsym=len(rc['sync'])+rc['payload_bytes']*2*7;N=nsym*31;b=bounds(base,p,N)
cs=np.concatenate([[0],np.cumsum(x)])
codes=np.array(rc['chip_candidates']);sync=np.array([1 if c=='1' else -1 for c in rc['sync']])
cands=[]
for st in range(rc['start_interval'][0],rc['start_interval'][1]+1):
    if st+b[16*31]>len(x): break
    chips=(cs[st+b[1:16*31+1]]-cs[st+b[:16*31]]).reshape(16,31)
    sc=(codes@chips.T)@sync
    for c in range(len(codes)): cands.append((abs(sc[c]),st,c,np.sign(sc[c])))
cands.sort(reverse=True)
tried=0;a1=None;seen=[]
for sc,st,c,pol in cands[:200]:
    if st+b[N]>len(x): continue
    chips=(cs[st+b[1:]]-cs[st+b[:-1]]).reshape(nsym,31)
    bits=((chips@codes[c])*pol>0).astype(int)[16:]
    W=rc['payload_bytes']*2
    words=bits.reshape(7,W).T
    nib=[]
    for w in words:
        v=[0]+list(w);s=sum(q for q in (1,2,4) if sum(v[i] for i in range(1,8) if i&q)&1)
        if s: v[s]^=1
        nib.append(v[3]*8+v[5]*4+v[6]*2+v[7])
    by=bytes(nib[i]*16+nib[i+1] for i in range(0,W,2))
    if zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big'): a1=by[:-4].decode();print(st,c,a1);break
o=obs(B)['press.json'];al=o['alphabet'];w=o['weights'];T=sum(w);cum=[0]
for v in w: cum.append(cum[-1]+v)
num=int(o['tag_hex'],16);den=1<<o['denominator_power'];msg=''
for i in range(o['length']):
    s=next(k for k in range(32) if num*T<den*cum[k+1])
    msg+=al[s];num=num*T-den*cum[s];den*=w[s]
a2=msg;print(zlib.crc32(msg.encode())==o['crc32'],a2)
submit(46,[a1,a2])
