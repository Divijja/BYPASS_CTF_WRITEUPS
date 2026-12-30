import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,base64
A,B=load(13);e=A['observations'][0]['json'];c=e['probes'];src=[];mp={}
I=[a[i:i+7] for a,b in c for i in range(0,len(a),7)];O=[b[i:i+7] for a,b in c for i in range(0,len(b),7)]
def ok(j,k,m):
    m=dict(m);r={v:u for u,v in m.items()}
    for x,y in zip(I,O):
        if m.setdefault(x[k],y[j])!=y[j] or r.setdefault(y[j],x[k])!=x[k]:return None
    return m
def rec(j,used,m):
    if j==7:yield used,m;return
    for k in range(7):
        if k not in used:
            q=ok(j,k,m)
            if q:yield from rec(j+1,used+[k],q)
a1=None
for pm,m in rec(0,[],{}):
    r={v:u for u,v in m.items()};t=e['target'];o=''
    for i in range(0,len(t),7):
        b=[None]*7
        for j,k in enumerate(pm):b[k]=r.get(t[i+j],'?')
        o+=''.join(b)
    print(pm,len(m),o)
    if hashlib.sha256(o[:e['length']].encode()).hexdigest()==e['answer_sha256']:a1=o[:e['length']]
print(a1);print(B['specification'])
g={o['name']:o for o in B['observations']};S=np.frombuffer(base64.b64decode(g['capture.i16']['base64']),'<i2').astype(float);P=np.frombuffer(base64.b64decode(g['pilot.i16']['base64']),'<i2')
rc=g['receiver.json']['json'];print({k:v for k,v in rc.items() if k!='chip_candidates'})
ed=np.nonzero(np.diff(np.sign(P)))[0];runs=np.diff(np.r_[-1,ed,len(P)-1]);print(len(S),runs.tolist())
w=(1+0)*0
nb=16+rc['payload_bytes']*14;nc=nb*31
res=[]
sy=np.array([1 if c=='1' else -1 for c in rc['sync']])
for base in rc['base_candidates']:
  for per in rc['extra_period_candidates']:
    L=np.array([base+(1 if (i+1)%per==0 else 0) for i in range(nc)]);tot=L.sum()
    for ci,ch in enumerate(rc['chip_candidates']):
        chips=np.repeat((sy[:,None]*np.array(ch)[None]).ravel(),L[:16*31]);n=len(chips)
        cc=np.array([S[s:s+n]@chips/n for s in range(rc['start_interval'][0],rc['start_interval'][1]+1)]);i=abs(cc).argmax();res.append((abs(cc[i]),cc[i],base,per,ci,int(i),int(tot)))
res.sort(reverse=True);print(res[:8]);a2=None
for _,sg,base,per,ci,st,tot in res[:6]:
    if st+tot>len(S):continue
    L=np.array([base+(1 if (i+1)%per==0 else 0) for i in range(nc)]);E=np.r_[0,np.cumsum(L)];ch=np.repeat(np.tile(rc['chip_candidates'][ci],nb),L)*S[st:st+tot]*np.sign(sg)
    cs=np.r_[0,np.cumsum(ch)][E[::31]];b=(np.diff(cs)>0).astype(int);pl=b[16:].reshape(7,-1).T
    o=[];err=0
    for w in pl:
        w=w.copy();s=0
        for i in range(7):
            if w[i]:s^=i+1
        if s:w[s-1]^=1;err+=1
        o.append(int(w[2]*8+w[4]*4+w[5]*2+w[6]))
    m=bytes(x<<4|y for x,y in zip(o[::2],o[1::2]));good=zlib.crc32(m[:32])==int.from_bytes(m[32:],'big');print(m,err,good,b[:16])
    if good:a2=m[:32].decode()
json.dump([a1,a2],open('a13.json','w'));print(unlock(14,[a1,a2]) is not None);show(14)
