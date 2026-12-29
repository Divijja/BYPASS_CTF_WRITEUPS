import sys,io,wave;sys.path.insert(0,'.')
from lib import *
import numpy as np
P=load(48)
D=P[0][2];c=D['terminal-card.json']
def wav(b):
    w=wave.open(io.BytesIO(b));return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float),w.getframerate()
tr,fs=wav(D['training.wav']);T=c['training_symbols'];n=len(tr)/len(T);r=n/int(c['nominal_training_samples'])
fr=c['nominal_frequency_candidates'];al=c['alphabet'];print(n,r)
def power(sig,a,b):
    a,b=int(round(a)),int(round(b));x=sig[a:b];t=np.arange(len(x))
    return np.array([abs(np.dot(x,np.exp(-2j*np.pi*f/r*t/fs))) for f in fr])/max(1,len(x))
book={}
for i,s in enumerate(T):
    pw=power(tr,i*n,(i+1)*n);a,b=sorted(np.argsort(pw)[-2:]);book[s]=(a,b)
assert len(set(book.values()))==32
sig,fs=wav(D['recording.wav']);t=np.arange(len(sig))
C=np.array([np.concatenate([[0],np.cumsum(sig*np.exp(-2j*np.pi*f/r*t/fs))]) for f in fr])
lows=np.array([book[s][0] for s in al]);highs=np.array([book[s][1] for s in al])
s0,s1=[int(v) for v in c['start_interval']];N=len(c['sync'])+int(c['payload_symbols'])+7;found=None
base=int(round(n))
for dl in c['actual_duration_delta_candidates']:
  for S_,L_ in ((base,base+dl),(base-dl,base),(base-dl/2,base+dl/2)):
    for order in((S_,L_),(L_,S_)):
        off=np.concatenate([[0],np.cumsum([order[i%2] for i in range(N)])])
        st=np.arange(s0,s1+1);E=np.round(st[:,None]+off[None,:]).astype(int)
        ok=E[:,-1]<=len(sig)+10;st=st[ok];E=np.minimum(E[ok],len(sig))
        if not len(st): continue
        k=len(c['sync']);A=np.abs(C[:,E[:,1:k+1]]-C[:,E[:,:k]])
        idx=[al.index(ch) for ch in c['sync']]
        sc=sum((A[lows[s],:,i]+A[highs[s],:,i])/np.maximum(1,E[:,i+1]-E[:,i]) for i,s in enumerate(idx))
        for q in np.argsort(sc)[::-1][:40]:
            e=E[q];B=np.abs(C[:,e[1:]]-C[:,e[:-1]])
            m=''.join(al[v] for v in (B[lows]+B[highs]).argmax(0))
            v=0
            for ch in m[-7:]: v=v*32+al.index(ch)
            msg=m[k:-7]
            if m[:k]==c['sync'] and zlib.crc32(msg.encode())==v: found=msg;break
        if found: break
    if found: break
  if found: break
assert found
a1=found+'|'+','.join('%d/%d'%(fr[book[s][0]],fr[book[s][1]]) for s in al)
m=P[1][2]['phase-mesh.json'];p=int(m['modulus']);an,av=m['anchor'];av=int(av);N=m['nodes'];E=m['readings']
dl={}
for e in E: dl[e['a'],e['b']]=e['delta'];dl[e['b'],e['a']]=-e['delta']%p
ph={u:(av if u==an else (av+collections.Counter((dl[an,v]+dl[v,u])%p for v in N if v not in(an,u)).most_common(1)[0][0])%p) for u in N}
for it in range(10):
    for u in N:
        if u!=an: ph[u]=collections.Counter((ph[v]+dl[v,u])%p for v in N if v!=u).most_common(1)[0][0]
bp=sorted(e['id'] for e in E if (ph[e['b']]-ph[e['a']])%p!=e['delta']%p)

assert len(bp)==int(m['faults'])
a2=','.join(str(ph[u]) for u in N)+'|'+','.join(bp)
open('a48.txt','w').write(a1+'\n'+a2);print(a1[:70])
