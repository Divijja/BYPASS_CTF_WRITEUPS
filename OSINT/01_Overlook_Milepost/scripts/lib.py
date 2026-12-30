import zlib,struct,json,hashlib,hmac,base64
def notebook():
    d=open('Overlook_Milepost.png','rb').read();i=8
    while i<len(d):
        n,t=struct.unpack('>I4s',d[i:i+8])
        if t==b'tEXt': return json.loads(d[i+8:i+8+n].split(b'\0',1)[1])['notebook']
        i+=12+n
def unlock(n,prev):
    N=notebook();p=N['pages'][n-1];b=base64.b64decode(p['body'])
    k=hashlib.sha256(prev.encode()+bytes.fromhex(N['salt'])).digest()
    ks=b''.join(hmac.new(k,struct.pack('>HI',n,c),hashlib.sha256).digest() for c in range(len(b)//32+1))
    try:t=zlib.decompress(bytes(x^y for x,y in zip(b,ks)))
    except zlib.error: return None
    assert hashlib.sha256(t).hexdigest()==p['sha256']
    open(f'n{n}.txt','wb').write(t);return t
def show(t,lim=1500):
    try:j=json.loads(t)
    except Exception: print(t[:6000]);return
    print({k:v for k,v in j.items() if k not in('description','evidence')});print(j['description'])
    for e in j['evidence']:
        print('##',e['name'],{k:(v if len(str(v))<lim else str(v)[:lim]+f'...[{len(str(v))}]') for k,v in e.items() if k!='name'})
