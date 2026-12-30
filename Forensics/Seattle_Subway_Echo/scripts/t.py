import struct,sys,numpy as np
d=open(sys.argv[1],'rb').read();i=12
while i+8<=len(d):
    t,n=struct.unpack('<4sI',d[i:i+8]);b=d[i+8:i+8+n];print(t,n)
    open('c_'+t.decode('latin1').strip().replace('/','_')+'.bin','wb').write(b)
    if t==b'fmt ':print(struct.unpack('<HHIIHH',b[:16]))
    elif t!=b'data':print(b[:9000] if all(9<=c<127 for c in b[:300]) else b[:100])
    i+=8+n+(n&1)
print('trail',len(d)-i)
