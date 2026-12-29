import hashlib,zlib,struct
A=open('ARCV.bin','rb').read();R=[];i=0
while i<len(A):
    n=int.from_bytes(A[i:i+4],'big');R.append(A[i+4:i+4+n]);i+=4+n
def op(seq,prev):
    c=R[seq-1];k=hashlib.shake_256(b'HA'+seq.to_bytes(4,'big')+prev.encode()).digest(len(c))
    d=zlib.decompress(bytes(x^y for x,y in zip(c,k)))
    assert d[:4]==b'CVM4'
    i=4;o=[];sp=None
    while i<len(d):
        t=d[i:i+4].decode();n=int.from_bytes(d[i+4:i+8],'big');v=d[i+8:i+8+n];i+=8+n
        if t=='SPEC': sp=v.decode()
        elif t=='DATA': o.append((sp,v))
        else: print('OTHER TAG',t,v[:200])
    return o
