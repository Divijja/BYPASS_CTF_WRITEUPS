import json, hashlib, hmac, zlib, random, math
P=json.load(open('../payload.bin'))
obs=P['observations']; n=50
adj=[[] for _ in range(n)]
for i,j,p,w in obs: adj[i].append((j,p,w)); adj[j].append((i,p,w))
ct=bytes.fromhex(P['sealed']['ciphertext']); want=P['sealed']['sha256']
def trial(bits):
    key=hashlib.sha256(json.dumps(bits,separators=(',',':')).encode()).digest()
    ks=b''.join(hmac.new(key,i.to_bytes(4,'big'),hashlib.sha256).digest() for i in range(len(ct)//32+1))
    pt=bytes(x^y for x,y in zip(ct,ks))
    return pt if hashlib.sha256(pt).hexdigest()==want else None
def cost(b): return sum(w for i,j,p,w in obs if b[i]^b[j]!=p)
seen=set(); best=10**9
rng=random.Random(1)
for it in range(4000):
    b=[1]*25+[0]*25; rng.shuffle(b)
    c=cost(b); s=sum((i+1)*x for i,x in enumerate(b))
    T=20.0
    while T>0.4:
        for _ in range(60):
            i=rng.randrange(n); j=rng.randrange(n)
            if b[i]==b[j]: continue
            if b[j]: i,j=j,i
            # move one from i to j
            d=0
            for k,p,w in adj[i]:
                if k==j: continue
                d+=w*(((0^b[k])!=p)-((1^b[k])!=p))
            for k,p,w in adj[j]:
                if k==i: continue
                d+=w*(((1^b[k])!=p)-((0^b[k])!=p))
            ns=s-(i+1)+(j+1)
            dd=d+6*((ns%17!=7)-(s%17!=7))
            if dd<=0 or rng.random()<math.exp(-dd/T):
                b[i],b[j]=0,1; c+=d; s=ns
                if s%17==7 and c<=min(best+4,131):
                    t=tuple(b)
                    if t not in seen:
                        seen.add(t)
                        if c<best: best=c; print('best',c,'iter',it,flush=True)
                        r=trial(list(t))
                        if r:
                            print('cost',c,''.join(map(str,t)))
                            try: r=zlib.decompress(r)
                            except Exception: pass
                            print('PLAINTEXT',r); raise SystemExit
        T*=0.93
    if it%100==99: print('it',it,'best',best,'seen',len(seen),flush=True)
