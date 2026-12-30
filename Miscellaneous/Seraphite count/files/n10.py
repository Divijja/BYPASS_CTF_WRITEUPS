import json,random,itertools
exec(open('chain.py').read())
j=json.load(open('note10.json'))['evidence'][0]['json']
print({k:(v if k!='examples' else len(v)) for k,v in j.items()})
ex=j['examples']
mon=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<k) for i,k in itertools.combinations(range(8),2)]
row=lambda x:sum(1<<i for i,m in enumerate(mon) if x&m==m)
R=[row(x) for x,y in ex]
random.seed(0);F=[]
for bit in range(8):
    B=[y>>bit&1 for x,y in ex];best=None
    for it in range(100000):
        piv={}
        for k in random.sample(range(len(ex)),len(ex)):
            m,v=R[k],B[k]
            for b,(pm,pv) in piv.items():
                if m>>b&1:m^=pm;v^=pv
            if m:
                b=m.bit_length()-1
                for kk,(pm,pv) in list(piv.items()):
                    if pm>>b&1:piv[kk]=(pm^m,pv^v)
                piv[b]=(m,v)
                if len(piv)==37:break
        c=sum(1<<b for b,(m,v) in piv.items() if v)
        err=sum((bin(R[k]&c).count('1')&1)!=B[k] for k in range(len(ex)))
        if best is None or err<best[0]: best=(err,c)
        if err<=len(ex)*0.12 and it>2000: break
    print(bit,best[0]);F.append(best[1])
P=[sum((bin(row(x)&F[b]).count('1')&1)<<b for b in range(8)) for x in range(256)]
print(len(set(P)), sum(bin(P[x]^y).count('1')>1 for x,y in ex))
inv={p:i for i,p in enumerate(P)}
msg=[v for k,v in j.items() if k not in('width','algebraic_degree_bound','examples')][0]
data=bytes.fromhex(msg) if isinstance(msg,str) else bytes(msg)
m=bytes(inv[b] for b in data).decode()
a=m+'|'+bytes(P).hex();print(m)
json.dump(a,open('a10.json','w'))
unlock(11,a)
