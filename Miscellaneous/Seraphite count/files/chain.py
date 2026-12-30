# common: decrypt helpers; answers.json holds answers to notes 1..N
exec(open('solve.py').read().split("salt=bytes")[0].replace("print(","(lambda *a:None)("))
import os
salt=bytes.fromhex(nb['salt'])
def dec(n,pa):
    body=base64.b64decode(''.join(bodies[n][k] for k in sorted(bodies[n])))
    key=hashlib.sha256(pa.encode()+salt).digest()
    ks=b'';c=0
    while len(ks)<len(body):
        ks+=hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest();c+=1
    out=zlib.decompress(bytes(a^b for a,b in zip(body,ks)))
    assert hashlib.sha256(out).hexdigest()==pages[n]['sha256']
    return out.decode()
def unlock(n,ans):
    out=dec(n,ans)
    open('note%d.json'%n,'w').write(out)
    print(len(out)); 
    try:
        d=json.loads(out); print(d.get('description')); 
        for e in d.get('evidence',[]): print(e['name'],json.dumps(e.get('json',e))[:600])
    except ValueError: print(out)
