import struct,numpy as np
d=open('Seattle_Subway_Echo.wav','rb').read();print(len(d),d[:12]);i=12
while i+8<=len(d):
    t,n=struct.unpack('<4sI',d[i:i+8]);b=d[i+8:i+8+n];print(t,n,b[:3000] if t!=b'data' else '')
    if t==b'fmt ':f=struct.unpack('<HHIIHH',b[:16]);print(f)
    if t==b'data':D=b
    i+=8+n+(n&1)
print('trail',d[i:][:200])
ch,bits=f[1],f[5]
if bits==16:a=np.frombuffer(D,'<i2').reshape(-1,ch)
elif bits==32:a=np.frombuffer(D,'<f4' if f[0]==3 else '<i4').reshape(-1,ch)
elif bits==24:
    q=np.frombuffer(D,np.uint8).reshape(-1,3).astype(np.int32);a=((q[:,0]|q[:,1]<<8|q[:,2]<<16)<<8>>8).reshape(-1,ch)
else:a=np.frombuffer(D,np.uint8).reshape(-1,ch).astype(int)-128
np.save('a.npy',a);print(a.shape,a.dtype,a.min(0),a.max(0),a.shape[0]/f[2]);print(a[:20])
a=a.astype(float);B=max(1,len(a)//80)
for k in range(0,len(a),B):print(k,np.sqrt((a[k:k+B]**2).mean(0)).round(3),end=' ')
