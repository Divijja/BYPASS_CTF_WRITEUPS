import json,struct,hashlib,zlib
def recs():
    d=open('./c_ecAR.bin','rb').read();i=0;o=[]
    while i+4<=len(d):
        n=struct.unpack('>I',d[i:i+4])[0];o.append(d[i+4:i+4+n]);i+=4+n
    return o
def unlock(n,prev):
    c=recs()[n-1]
    for p in ([prev] if isinstance(prev,(str,bytes)) else ['\n'.join(prev)]):
        if isinstance(p,str):p=p.encode()
        k=hashlib.shake_256(b'EC'+struct.pack('>I',n)+p).digest(len(c))
        try:t=zlib.decompress(bytes(x^y for x,y in zip(c,k)))
        except zlib.error:return None
        open(f'./r{n}.bin','wb').write(t);return t
def parts(t):
    if t[:4]!=b'LNP3':return None
    i=4;o=[]
    while i+4<=len(t):
        n=struct.unpack('<I',t[i:i+4])[0];o.append(t[i+4:i+4+n]);i+=4+n
    return o
def load(n): return [json.loads(p) for p in parts(open(f'./r{n}.bin','rb').read())]
def sk(x,d=0,L=700):
    if isinstance(x,dict):
        for k,v in x.items():
            s=json.dumps(v)
            if len(s)<L or (isinstance(v,dict) and len(v)>40 and not print(" "*d+k,":",s[:1500])):print(" "*d+k,':',s)
            else:print(' '*d+k,':',type(v).__name__,len(v));sk(v,d+2,L)
    elif isinstance(x,list):
        for v in x[:3]:
            s=json.dumps(v)
            if len(s)<L:print(' '*d+'-',s)
            else:print(' '*d+'-',type(v).__name__,len(v));sk(v,d+2,L)
        if len(x)>3:print(' '*d+f'... {len(x)}')
    else:print(' '*d+str(x)[:4000]+('...%d'%len(x) if len(str(x))>4000 else ''))
def show(n,L=700):
    t=open(f'./r{n}.bin','rb').read();p=parts(t)
    if p is None:print(t[:3000]);return
    print('RECORD',n,len(p),'parts',[len(x) for x in p])
    for j,x in enumerate(p):
        print('=== part',j);sk(json.loads(x),0,L)
