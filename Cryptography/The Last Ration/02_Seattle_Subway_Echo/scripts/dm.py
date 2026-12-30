import numpy as np,base64,zlib,json
a=np.fromfile('c_data.bin','<i2').astype(float).reshape(-1,384);F=np.abs(np.fft.rfft(a,axis=1))
lo=F[:,12:20];hi=F[:,32:40];s=list(zip(lo.argmax(1).tolist(),hi.argmax(1).tolist()))
q=[min((np.sort(x)[-1]/np.sort(x)[-2]) for x in(l,h)) for l,h in zip(lo,hi)];print('margin',min(q))
A='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';m=dict(zip(s[:32],A));print(len(m),s[:32])
t=''.join(m.get(x,'?') for x in s[32:]);print(t,len(t))
r=base64.b32decode(t+'='*(-len(t)%8));print(r)
c=json.loads(open('c_ecOR.bin').read())['dispatch_crc']
for v in(r,r.rstrip(b'\0')):print(v,zlib.crc32(v)==c)
open('dispatch','wb').write(r.rstrip(b'\0'))
