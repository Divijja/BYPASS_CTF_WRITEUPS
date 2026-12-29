import json,hmac,hashlib,sys,os
D=json.load(open('Salt_Lake_Cipher.json',encoding='utf-8'))
def canon(x): return json.dumps(x,separators=(',',':'),ensure_ascii=True).encode()
def page(n,prev):
    e=[e for e in D['sealed_experiments'] if e['number']==n][0]
    key=hashlib.sha256(canon(prev)).digest()
    c=bytes.fromhex(e['ciphertext']); nonce=bytes.fromhex(e['nonce'])
    s=b''.join(hmac.new(key,nonce+i.to_bytes(4,'big'),hashlib.sha256).digest() for i in range(len(c)//32+1))
    p=bytes(a^b for a,b in zip(c,s))
    assert hashlib.sha256(p).hexdigest()==e['digest'],'wrong previous answer'
    return p.decode()
def results():
    return json.load(open('res.json')) if os.path.exists('res.json') else {}
def submit(n,ans,show=True):
    p=page(n+1,ans)          # raises if ans is wrong
    r=results(); r[str(n)]=ans; json.dump(r,open('res.json','w'))
    print('solved',n); 
    if show: print(p)
def get(n):
    return json.loads(page(n,results()[str(n-1)]))
