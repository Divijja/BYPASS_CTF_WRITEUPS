import struct,hashlib,zlib
b=open('m.png','rb').read();i=8;R={}
while i<len(b):
    n,=struct.unpack('>I',b[i:i+4])
    if b[i+4:i+8]==b'aSTr':
        d=b[i+8:i+8+n];R[struct.unpack('>I',d[:4])[0]]=d[4:]
    i+=n+12
def dec(s,prev,raw=False):
    c=R[s];k=hashlib.shake_256(b'AM'+struct.pack('>I',s)+prev.encode()).digest(len(c))
    p=bytes(x^y for x,y in zip(c,k))
    return p if raw else zlib.decompress(p).decode()
