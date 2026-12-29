import sys,io,wave;sys.path.insert(0,'.')
from lib import *
import numpy as np
P=load(34)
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
d=P[1][2]['clock-register.json'];G=d['gain_options'];bl,bh=[int(v) for v in d['bias_bounds']];pl,ph=[int(v) for v in d['step_period_bounds']]
cal=collections.defaultdict(list)
for x in d['calibration']: cal[x['device']].append((x['reference'],x['raw']))
F={}
for k,v in cal.items():
    s=[]
    for g in G:
        for p in range(pl,ph+1):
            b,m=collections.Counter(y-g*x-x//p for x,y in v).most_common(1)[0]
            if m==len(v)-5 and bl<=b<=bh: s.append((g,b,p))
    assert len(s)==1,(k,s);F[k]=s[0]
ev=[]
for e in d['events']:
    g,b,p=F[e['device']];v=e['raw']-b;t0=v*p//(g*p+1)
    ts=[t for t in range(t0-3,t0+4) if g*t+t//p==v];assert len(ts)==1;ev.append((ts[0],e['id']))
a2=','.join(i for t,i in sorted(ev))+'|'+';'.join('%s:%d,%d,%d'%(k,*F[k]) for k in sorted(F))
print(a1[:80]);open('a34.txt','w').write(a1+'\n'+a2)
