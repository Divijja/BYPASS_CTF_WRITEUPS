import zlib,wave,json
import numpy as np
exec(open('nx.py').read())
card=[e for e in json.load(open('n19.json',encoding='utf-8'))['evidence'] if e['name']=='terminal-card.json'][0]['json']
def load(f):
    w=wave.open(f);return np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
tr=load('training.wav');rec=load('recording.wav')
sym=len(tr)//32;fac=sym/card['nominal_training_samples'];F=card['nominal_frequency_candidates'];print(sym,fac)
def pair(x):
    x=x[20:-20];t=np.arange(len(x))/8000;h=np.hanning(len(x))
    p=np.array([abs(np.sum(x*h*np.exp(-2j*np.pi*f/fac*t))) for f in F])
    o=np.argsort(p)[::-1];return tuple(sorted((F[o[0]],F[o[1]]))),p[o[1]]/(p[o[2]]+1e-9)
A=card['alphabet'];book={}
for i,c in enumerate(card['training_symbols']):
    k,q=pair(tr[i*sym:(i+1)*sym]);book[c]=k
assert len(set(book.values()))==32
inv={v:k for k,v in book.items()};best=[]
S=len(card['sync'])+card['payload_symbols']+7
for d in card['actual_duration_delta_candidates']:
  for first in (0,1):
    lens=[sym+d*((i+first)%2) for i in range(S)]
    for st in range(0,601,4):
        if st+sum(lens)>len(rec):break
        pos=st;out='';q=0
        for L in lens:
            k,m=pair(rec[pos:pos+L]);pos+=L;out+=inv.get(k,'?');q+=min(m,20)
        best.append((out.startswith(card['sync']),q,d,first,st,out))
best.sort(reverse=True)
for b in best[:5]:print(b)
for b in best:
    if not b[0] or '?' in b[5]:continue
    msg=b[5][6:70];crc=0
    for c in b[5][70:]:crc=crc*32+A.index(c)
    if zlib.crc32(msg.encode())==crc:
        ans=msg+'|'+','.join(f'{book[c][0]}/{book[c][1]}' for c in A);print(ans);submit(20,ans);break
else:print('no crc')
