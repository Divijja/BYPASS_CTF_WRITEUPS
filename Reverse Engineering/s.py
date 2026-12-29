import json,hashlib,hmac,base64,zlib,struct
d=open('Jackson_Gatekeeper.bin','rb').read()
n=int.from_bytes(d[7:11],'little'); j=json.loads(d[11:11+n]); P=d[11+n:]
print(len(P))
def step(op,a,s,r,pc):
    s=list(s);r=list(r);np=pc+1
    p=s.pop
    if op=='PUSH': s.append(a)
    elif op=='LOAD': s.append(r[a%8])
    elif op=='SAVE': r[a%8]=p()
    elif op in('ADD','SUB','XOR','AND','OR','MUL'):
        b=p();x=p()
        s.append({'ADD':x+b,'SUB':x-b,'XOR':x^b,'AND':x&b,'OR':x|b,'MUL':x*b}[op]&65535)
    elif op=='ROT':
        k=a%16;x=p();s.append(((x<<k)|(x>>(16-k)))&65535)
    elif op=='DUP': s.append(s[-1])
    elif op=='SWAP': s[-1],s[-2]=s[-2],s[-1]
    elif op=='DROP': p()
    elif op=='NEG': s.append(-p()&65535)
    elif op=='SELECT':
        c=p();b=p();x=p();s.append(x if c else b)
    elif op=='JNZ':
        if p(): np=a
    return s,r,np
res=[]
for m in j['modules']:
    c={}
    for t in m['calibration']:
        o,a=t['word'];ok=set()
        for name in j['possible_operations']:
            try:
                if list(step(name,a,*t['before']))==t['after']: ok.add(name)
            except IndexError: pass
        c[o]=c.get(o,ok)&ok
    for _ in range(20):
        for o,v in c.items():
            if len(v)==1:
                for q,w in c.items():
                    if q!=o: w-=v
    print(m['module'],len(c),{o:v for o,v in c.items() if len(v)!=1})
    for g in m['programs']:
        b=P[g['offset']:g['offset']+3*g['words']]
        W=[(b[i],int.from_bytes(b[i+1:i+3],'little')) for i in range(0,len(b),3)]
        print(' unknown',{o for o,_ in W if o not in c},end='')
        s,r,pc=g['initial_stack'],g['initial_registers'],0;k=0
        while pc<g['words'] and k<10**6:
            o,a=W[pc];(op,)=c[o];s,r,pc=step(op,a,s,r,pc);k+=1
        print(' steps',k,'pc',pc,len(s))
        res.append([s,r,pc])
tok=hashlib.sha256(json.dumps(res,separators=(',',':')).encode()).hexdigest()
print(tok)
nb=j['notebook'];salt=bytes.fromhex(nb['salt']);prev=tok
def dec(pg,prev):
    n=pg['number'];key=hashlib.sha256(prev.encode()+salt).digest();body=base64.b64decode(pg['body'])
    ks=b''.join(hmac.new(key,struct.pack('>HI',n,i),'sha256').digest() for i in range(len(body)//32+1))
    pt=zlib.decompress(bytes(x^y for x,y in zip(body,ks)))
    assert hashlib.sha256(pt).hexdigest()==pg['sha256']
    return pt.decode()
x=dec(nb['pages'][0],tok); open('p1.txt','w').write(x); print(len(x)); print(x[:6000])
