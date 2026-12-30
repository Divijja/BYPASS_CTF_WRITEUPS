import random,zlib,itertools
exec(open('nx.py').read())
e=json.load(open('n11.json'))['evidence'][0]['json'];ex=e['examples']
mon=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i,j in itertools.combinations(range(8),2)]
phi=lambda x:sum(1<<k for k,m in enumerate(mon) if x&m==m)
P=[phi(x) for x,y in ex];random.seed(1)
par=lambda v:bin(v).count('1')&1
fs=[]
for bit in range(8):
    best=(0,None)
    for it in range(20000):
        piv={}
        for i in random.sample(range(len(ex)),len(ex)):
            m,v=P[i],ex[i][1]>>bit&1
            while m:
                b=m.bit_length()-1
                if b not in piv:piv[b]=(m,v);break
                m^=piv[b][0];v^=piv[b][1]
            if len(piv)==37:break
        x=0
        for b in sorted(piv):
            m,v=piv[b]
            if par(m&x)^v:x|=1<<b
        sc=sum(par(P[i]&x)==ex[i][1]>>bit&1 for i in range(len(ex)))
        if sc>best[0]:best=(sc,x)
        if it>300 and best[0]>0.85*len(ex):break
    print(bit,best[0],len(ex));fs.append(best[1])
S=[sum(par(phi(x)&fs[b])<<b for b in range(8)) for x in range(256)]
print(len(set(S)))
m=bytes(S.index(c) for c in e['ciphertext']);print(m,zlib.crc32(m)==e['crc32'])
submit(12,m.decode()+'|'+bytes(S).hex())
