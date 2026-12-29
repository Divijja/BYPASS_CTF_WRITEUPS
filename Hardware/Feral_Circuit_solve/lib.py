import hashlib,zlib,json,struct,os,sys
H=os.path.dirname(os.path.abspath(__file__))
blob=open(H+'/blob.bin','rb').read()
i=0;rec=[]
while i<len(blob):
    n=int.from_bytes(blob[i:i+4],'big');rec.append(blob[i+4:i+4+n]);i+=4+n
ANCHOR='DISPATCH-A0E25A9E8A60280987624EA7041BD051F20C1DBC90B6F84E'
def dec(seq,prev):
    r=rec[seq-1]
    ks=hashlib.shake_256(b'FC'+seq.to_bytes(4,'big')+prev.encode()).digest(len(r))
    return zlib.decompress(bytes(a^b for a,b in zip(r,ks)))
def parse(p):
    assert p[:4]==b'FWR3',p[:100]
    i=4;out=[]
    while i<len(p):
        tag=p[i:i+4];n=int.from_bytes(p[i+4:i+8],'big');body=p[i+8:i+8+n];i+=8+n
        if tag==b'SPEC':out.append({'spec':body.decode()})
        elif tag==b'DATA':out[-1]['data']={x['name']:x.get('json',x) for x in json.loads(body)}
        else:raise ValueError(tag)
    return out
