import json,hashlib,sys,struct
from functools import lru_cache
d=json.load(open(sys.argv[1]))
MOD=1000000007
S={}
def solver(n):
    def f(g): S[n]=g; return g
    return f
@solver("Two couriers")
def couriers(data):
    g=data["grid"];R=len(g);C=len(g[0])
    @lru_cache(None)
    def f(t,a,b):
        if t==R+C-2: return (0,1)
        best=None;cnt=0;t1=t+1
        for x in (a,a+1):
            for y in (b,b+1):
                if x>=R or y>=R or not(0<=t1-x<C) or not(0<=t1-y<C) or g[x][t1-x] is None or g[y][t1-y] is None: continue
                if x==y and t1!=R+C-2: continue
                r=f(t1,x,y)
                if r is None: continue
                v=r[0]+g[x][t1-x]+(g[y][t1-y] if x!=y else 0)
                if best is None or v>best: best,cnt=v,r[1]
                elif v==best: cnt+=r[1]
        return None if best is None else (best,cnt%MOD)
    r=f(0,0,0)
    return [r[0]+g[0][0],r[1]]
def dec(p,prev):
    key=hashlib.sha256(json.dumps(prev,separators=(',',':')).encode()).digest()
    ct=bytes.fromhex(p["ciphertext"]);n=bytes.fromhex(p["nonce"]);s=b''
    i=0
    while len(s)<len(ct):
        s+=hashlib.blake2s(n+struct.pack('>I',i),key=key,digest_size=32).digest();i+=1
    pt=bytes(a^b for a,b in zip(ct,s))
    assert hashlib.sha256(pt).hexdigest()==p["digest"],"BAD previous answer"
    return pt
try: exec(open('solvers.py').read())
except FileNotFoundError: pass
rec=d["first_docket"];res=S[rec["record"]](rec["data"]);print(rec["id"],res)
for p in d["remaining_dockets"]:
    pt=dec(p,res)
    if p is d["remaining_dockets"][-1]: print("TOKEN",pt.decode()); open('token.txt','w').write(pt.decode()); break
    rec=json.loads(pt)
    if rec["record"] not in S:
        print("NEXT",p["number"],pt.decode()); break
    res=S[rec["record"]](rec["data"]);print(rec["id"],rec["record"],json.dumps(res),flush=True)
