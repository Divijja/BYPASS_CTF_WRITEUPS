import zlib,hashlib,struct,json,sys
def records():
    s=open('out/stream.bin','rb').read();o=0;r=[]
    while o+4<=len(s):
        L=int.from_bytes(s[o:o+4],'little');r.append(s[o+4:o+4+L]);o+=4+L
    return r
def open_rec(i,prev):  # i 1-based, prev bytes
    ct=records()[i-1]
    pt=bytes(a^b for a,b in zip(ct,hashlib.shake_256(b'QB'+struct.pack('>I',i)+prev).digest(len(ct))))
    q=zlib.decompress(pt);assert q[:4]==b'NRC4'
    o=4;out=[]
    while o<len(q):
        l=int.from_bytes(q[o:o+4],'little');out.append(json.loads(q[o+4:o+4+l]));o+=4+l
    return out
def show(blocks,n=1500):
    for j,b in enumerate(blocks):
        print('=== puzzle',j,b['record']);print(b['specification'])
        for ob in b['observations']:
            t=json.dumps({k:v for k,v in ob.items() if k!='name'});print(' -',ob['name'],len(t),t[:n])
