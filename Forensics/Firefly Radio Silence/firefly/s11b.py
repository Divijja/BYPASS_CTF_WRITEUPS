from chain import *
import numpy as np
B=rec(11);card=B[1]['observations'][[o['name'] for o in B[1]['observations']].index('terminal-card.json')]['json']
tr=np.load('out/training.npy');x=np.load('out/recording.npy')
cand=np.array(card['nominal_frequency_candidates'],float)
S=len(tr)//32;c=S/640;fr=cand/c;fs=8000
cache={}
def E(L):
    if L not in cache:cache[L]=np.exp(-2j*np.pi*np.outer(fr,np.arange(L))/fs)
    return cache[L]
def pair(seg):
    p=np.abs(E(len(seg))@seg)/len(seg);o=np.argsort(p)[::-1]
    return tuple(sorted((int(cand[o[0]]),int(cand[o[1]])))), p[o[1]]/(p[o[2]]+1e-9), p[o[0]]+p[o[1]]
al=card['alphabet'];book={}
for i,ch in enumerate(card['training_symbols']):
    pr,q,_=pair(tr[i*S:(i+1)*S]);book[ch]=pr
assert len(set(book.values()))==32,len(set(book.values()))
rv={v:k for k,v in book.items()}
print(len(tr),S,len(x))
best=[]
for d in card['actual_duration_delta_candidates']:
    for sh in sorted({S,S-d,S-d//2,S-(d+1)//2}):
        for first in (0,1):
            for st in range(0,601,4):
                a=st;sc=0
                for i in range(6):
                    L=sh+d*((i+first)%2);pr,q,e=pair(x[a:a+L]);sc+=rv.get(pr)==card['sync'][i];a+=L
                if sc==6:best.append((d,sh,first,st))
print(len(best),collections.Counter((b[0],b[1],b[2]) for b in best)) if False else None
for d,sh,first,st in best:
    a=st;t=''
    for i in range(77):
        L=sh+d*((i+first)%2)
        if a+L>len(x):break
        t+=rv.get(pair(x[a:a+L])[0],'?');a+=L
    if len(t)==77 and '?' not in t:
        chk=0
        for ch in t[71:]:chk=chk*32+al.index(ch)
        msg=t[6:70] if False else t[6:70]
        if zlib.crc32(msg.encode())==chk:
            a2=msg+'|'+','.join(f'{book[ch][0]}/{book[ch][1]}' for ch in al);print(d,sh,first,st,a2);break
save(11,[open('out/p11.txt').read(),a2]);show(rec(12),700)
