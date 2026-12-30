import sys;sys.path.insert(0,'.')
from el import *
import base64,numpy as np
A,B=load(18);print(B['specification']);e=A['observations'][0]['json'];al=e['alphabet'];n=e['original_length']
def anc(c):
    b=[]
    if len(c)==n-1:b=[c[:i]+a+c[i:] for i in range(n) for a in al]
    elif len(c)==n+1:b=[c[:i]+c[i+1:] for i in range(n+1)]
    s=set()
    for w in set(b):
        for i in range(n):
            for a in al:s.add(w[:i]+a+w[i+1:])
    return s
def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1):q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
o={}
for r in e['records']:
    cs=sorted(r['copies'],key=lambda c:-len(c));s=anc(cs[0])&anc(cs[1])
    h=[w for w in s if zlib.crc32(w.encode())==r['crc32'] and all(ed(w,c)<=2 for c in cs)];assert len(h)==1,h;o[r['index']]=h[0]
a1=''.join(o[i] for i in sorted(o));print(a1)
g={x['name']:x for x in B['observations']};c=g['terminal-card.json']['json']
wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float)
T,R=wav('training.wav'),wav('recording.wav');d=len(T)//32;fac=d/c['nominal_training_samples'];print(len(T),d,fac,len(R))
F=np.array(c['nominal_frequency_candidates']);sp=lambda x,f:abs(np.exp(-2j*np.pi*np.outer(F/f,np.arange(len(x)))/8000)@x)/len(x)
def cb(f):
    code={};q=0
    for i,s in enumerate(c['training_symbols']):
        m=sp(T[i*d:(i+1)*d],f);k=np.sort(m)[::-1];q+=k[:2].sum()-k[2:4].sum();code[s]=tuple(sorted(F[m.argsort()[-2:]].tolist()))
    return q,code
cand=[(cb(f)[0],f) for f in (fac,1/fac,1)];print(cand);f=max(cand)[1];code=cb(f)[1];print(len(set(code.values())),code)
# cumulative tone sums over recording
t=np.arange(len(R));Z=np.array([np.r_[0,np.cumsum(R*np.exp(-2j*np.pi*q/f*t/8000))] for q in F]);ix={int(q):i for i,q in enumerate(F)}
ab=c['alphabet'];CI=np.array([[ix[code[s][0]],ix[code[s][1]]] for s in ab]);nz=c['payload_symbols'];ns=6+nz+7
def E(a,b):
    m=abs(Z[:,b]-Z[:,a])/(b-a);return m[CI[:,0]]+m[CI[:,1]]
res=[]
for base in sorted({d,640,round(640*f),round(640/f)}|set(range(560,720,2))):
  for dl in c['actual_duration_delta_candidates']:
    for od in(0,1):
      L=[base+(dl if i%2==od else 0) for i in range(ns)];tot=sum(L)
      for st in range(0,601,20):
        if st+tot>len(R)+5:break
        p=st;q=0
        for i,s in enumerate(c['sync']):
            q+=E(p,p+L[i])[ab.index(s)];p+=L[i]
        res.append((q,base,dl,od,st))
res.sort(reverse=True);print(res[:5]);a2=None
for q,base,dl,od,st0 in res[:300]:
  for st in range(max(0,st0-20),st0+21,10):
    L=[base+(dl if i%2==od else 0) for i in range(ns)];P=st+np.r_[0,np.cumsum(L)]
    if P[-1]>len(R):continue
    m=''.join(ab[E(P[i],P[i+1]).argmax()] for i in range(ns))
    v=0
    for ch in m[-7:]:v=v*32+ab.index(ch)
    if zlib.crc32(m[6:6+nz].encode())==v:a2=m[6:6+nz]+'|'+','.join('%d/%d'%code[s] for s in ab);print('CRC ok',base,dl,od,st,m);break
  if a2:break
json.dump([a1,a2],open('a18.json','w'));t=unlock(19,[a1,a2]);print(t)
