from common import *
def solve(M,n,p):
    r=0;piv=[]
    for c in range(n):
        i=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if i is None: continue
        M[r],M[i]=M[i],M[r];iv=pow(M[r][c],-1,p);M[r]=[v*iv%p for v in M[r]]
        for j in range(len(M)):
            if j!=r and M[j][c]: f=M[j][c];M[j]=[(u-f*v)%p for u,v in zip(M[j],M[r])]
        piv.append(c);r+=1
    if any(M[i][n] for i in range(r,len(M))) or r<n: print('rank/incons',r,n)
    return [M[i][n] for i in range(n)]
R=load(4);J=obs(R[0],'observations.json');print({k:(len(v) if isinstance(v,list) else v) for k,v in J.items()})
p=257;N=17
M=[[x[(i-j)%N] for j in range(N)]+[y[i]] for x,y in J['probes'] for i in range(N)]
k=solve(M,N,p)
A=[[k[(i-j)%N] for j in range(N)] for i in range(N)]
out=[]
for key,v in J.items():
    if key=='target':
        print(key)
        blocks=v if isinstance(v[0],list) else [v]
        for b in blocks: out+=solve([A[i]+[b[i]] for i in range(N)],N,p)
s=bytes(out).rstrip(b'\0');print(s,hashlib.sha256(s).hexdigest()==J['answer_sha256'])
open('a4a.txt','w').write(bytes(out).rstrip(b'\0').decode())

R=load(4);o=R[1]['observations']
import wave,io
for x in o:
    if 'base64' in x:
        b=base64.b64decode(x['base64']);open(x['name'],'wb').write(b);w=wave.open(x['name']);print(x['name'],w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())

import numpy as np,wave
R=load(4);C=obs(R[1],'receiver-card.json')
def rd(n):
    w=wave.open(n);a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float);return a[:,0]-a[:,1]
pl=rd('pilot.wav');nz=np.nonzero(np.abs(pl)>50)[0]
br=np.nonzero(np.diff(nz)>40)[0];st=[nz[0]]+[nz[i+1] for i in br];en=[nz[i] for i in br]+[nz[-1]]
L=[e-s+1 for s,e in zip(st,en)];print(L)
sc=sum(L)/1440;print(sc,[l/n for l,n in zip(L,C['nominal_pilot_samples'])])
dur=[round(n*sc) for n in C['nominal_pilot_samples']]
x=rd('receiver.wav');A=C['alphabet']
lo=[f/sc for f in C['low_nominal_hz']];hi=[f/sc for f in C['high_nominal_hz']]
cs={}
for f in lo+hi: cs[f]=np.concatenate([[0],np.cumsum(x*np.exp(-2j*np.pi*f*np.arange(len(x))/8000))])
def sym(s,e):
    a=max(range(4),key=lambda i:abs(cs[lo[i]][e]-cs[lo[i]][s]));b=max(range(8),key=lambda i:abs(cs[hi[i]][e]-cs[hi[i]][s]));return A[a*8+b]
def find():
  for t0 in range(C['start_interval'][0],C['start_interval'][1]+1):
    for first in(0,1):
        t=t0;s=''
        for i in range(61):
            d=dur[(first+i)%2]
            if t+d>len(x):break
            s+=sym(t+10,t+d-10);t+=d
        if len(s)==61 and s[:6]==C['sync']:
            v=0
            for ch in s[54:]: v=v*32+A.index(ch)
            if zlib.crc32(s[6:54].encode())==v: print(s[6:54]);open('a4b.txt','w').write(s[6:54]);return
find()

advance(4,[open('a4a.txt').read(),open('a4b.txt').read()])
