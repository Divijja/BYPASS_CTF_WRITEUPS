import sys;sys.path.insert(0,'.')
from el import *
import numpy as np
A,B=load(14);e=A['observations'][0]['json'];l=A['observations'][1]['json'];sy=e['symbols'];X=e['examples']
M=np.array([[x['gloss'].count(s) for s in sy] for x in X],float);y=np.array([len(x['encoded']) for x in X],float)
L,_,rk,_=np.linalg.lstsq(M,y,rcond=None);L={s:int(round(v)) for s,v in zip(sy,L)};print(rk,L,abs(M@np.array(list(L.values()))-y).max())
D={}
for x in X:
    i=0
    for s in x['gloss']:
        w=x['encoded'][i:i+L[s]];i+=L[s]
        assert D.setdefault(s,w)==w
R={v:k for k,v in D.items()};o='';c=''
for ch in l['encoded']:
    c+=ch
    if c in R:o+=R[c];c=''
print(o,c,len(o)==l['symbol_count'],zlib.crc32(o.encode())==l['crc32']);a1=o+'|'+','.join(D[s] for s in sy)
g={o['name']:o['json'] for o in B['observations']};T=g['known-experiments.json']['training'];E=g['capture.json'];mk=[]
par=lambda v:v.bit_count()&1
P=[]
for t in T:
    h=0
    for i,b in enumerate(t['input']):
        x=h<<1|int(b);h=x&15;P.append((x,[int(q) for q in t['output'][3*i:3*i+3]]))
for j in range(3):
    c=sorted((sum(par(x&m)^p!=q[j] for x,q in P),m,p) for m in range(1,32) for p in(0,1));print(c[:2],len(P));mk.append(c[0][1:])
out=[[par(x&m)^p for m,p in mk] for x in range(32)];enc=list(map(int,E['encoded']))
st={0:(0,())};n=len(enc)//3
st={0:(0,None)}
for i in range(n):
    r=enc[3*i:3*i+3];ns={}
    for h,(c,p) in st.items():
        for b in(0,1):
            if i>=n-E['tail_bits'] and b:continue
            x=h<<1|b;d=c+sum(u!=v for u,v in zip(out[x],r))
            if x&15 not in ns or d<ns[x&15][0]:ns[x&15]=(d,(b,p))
    st=ns
d,p=st[0];bits=[]
while p:bits.append(p[0]);p=p[1]
bits=bits[::-1];m=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,E['payload_bytes']*8,8))
print(d,m,zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big'))
a2=m[:-4].decode()+'|'+','.join(str(x[0]) for x in mk)+'|'+''.join(str(x[1]) for x in mk)
json.dump([a1,a2],open('a14.json','w'));print(unlock(15,[a1,a2]) is not None);show(15)
