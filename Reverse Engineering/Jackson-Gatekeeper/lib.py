import json,itertools,collections,hashlib,hmac,base64,zlib,struct
d=open('Jackson_Gatekeeper.bin','rb').read()
n=int.from_bytes(d[7:11],'little');nb=json.loads(d[11:11+n])['notebook'];salt=bytes.fromhex(nb['salt'])
def note(k,prev):
    pg=nb['pages'][k-1];key=hashlib.sha256(prev.encode()+salt).digest();body=base64.b64decode(pg['body'])
    ks=b''.join(hmac.new(key,struct.pack('>HI',k,i),'sha256').digest() for i in range(len(body)//32+1))
    pt=zlib.decompress(bytes(x^y for x,y in zip(body,ks)));assert hashlib.sha256(pt).hexdigest()==pg['sha256']
    return pt.decode()
def show(k,prev):
    t=note(k,prev);open(f'p{k}.txt','w').write(t)
    try: y=json.loads(t)
    except Exception: print('PLAIN',t);return
    print('NOTE',k,len(t));print(y['description'])
    for e in y['evidence']:
        v=e.get('json',e)
        if isinstance(v,dict): print('##',e['name'],{a:(json.dumps(b)[:500]) for a,b in v.items()})
        else: print('##',e['name'],str(v)[:500])
def load(k,ans):
    return {e['name']:e.get('json',e.get('base64',e)) for e in json.loads(note(k,ans))['evidence']}
