import json,hashlib
import os
d=json.load(open(os.environ['FIT_JSON'],encoding='utf-8'))  # set by run_all.py
def canon(r): return json.dumps(r,separators=(',',':'),ensure_ascii=True).encode()
def dec(i,result):
    p=d['sealed_experiments'][i]
    key=hashlib.sha256(canon(result)).digest()
    ct=bytes.fromhex(p['ciphertext']);n=bytes.fromhex(p['nonce'])
    s=b''.join(hashlib.sha3_256(key+n+c.to_bytes(4,'big')).digest() for c in range(len(ct)//32+1))
    pt=bytes(a^b for a,b in zip(ct,s))
    return pt if hashlib.sha256(pt).hexdigest()==p['digest'] else None
F={'AND':lambda a,b:a&b,'OR':lambda a,b:a|b,'XOR':lambda a,b:a^b,'NAND':lambda a,b:1-(a&b),'NOR':lambda a,b:1-(a|b),'XNOR':lambda a,b:1-(a^b)}
import os
def load(n): return json.load(open(f'page{n:02}.json'))
def submit(n,result):
    """result of record n unlocks record n+1"""
    pt=dec(n-1,result)
    if pt is None: print('WRONG');return
    open(f'result{n:02}.json','wb').write(canon(result))
    open(f'page{n+1:02}.json','wb').write(pt)
    try:
        r=json.loads(pt)
        print(r.get('id'),r.get('record'));print(r.get('specification'))
        x=r.get('data')
        print({k:(json.dumps(v)[:300]) for k,v in x.items()} if isinstance(x,dict) else json.dumps(x)[:600])
        print([k for k in r])
    except ValueError: print('TOKEN',pt)
