exec(open('chain.py').read())
E=json.loads(open('page6.json').read())['evidence']
cap=E[0]['json'];tr=E[1]['json']['training']
par=lambda v:bin(v).count('1')&1
masks=[];pol=[]
for ch in range(3):
    res=[]
    for m in range(1,32):
        for q in range(2):
            err=0
            for t in tr:
                h=0
                for i,b in enumerate(t['input']):
                    x=h<<1|int(b);err+=(par(x&m)^q)!=int(t['output'][3*i+ch]);h=x&15
            res.append((err,m,q))
    res.sort();print(res[:2]);masks.append(res[0][1]);pol.append(res[0][2])
y=cap['encoded'];best={0:(0,'')}
for i in range(len(y)//3):
    nx={}
    for h,(c,s) in best.items():
        for b in (0,1) if i<cap['payload_bytes']*8 else (0,):
            x=h<<1|b;cost=c+sum((par(x&m)^q)!=int(y[3*i+k]) for k,(m,q) in enumerate(zip(masks,pol)))
            if x&15 not in nx or cost<nx[x&15][0]: nx[x&15]=(cost,s+str(b))
    best=nx
c,s=best[0];n=cap['payload_bytes']*8
data=int(s[:n],2).to_bytes(n//8,'big');print(c,data)
assert zlib.crc32(data[:-4])==struct.unpack('>I',data[-4:])[0]
ans=data[:-4].decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pol))
open('ans6.txt','w').write(ans);print(ans);r=page(7,ans);print(r[:5000],len(r))
