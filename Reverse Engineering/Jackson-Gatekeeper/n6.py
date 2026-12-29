from lib import *
import random
E=load(6,open('a5').read())['logic-samples.json'];S=E['examples'];random.seed(1)
mons=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i in range(8) for j in range(i)]
row=lambda x:sum(1<<k for k,m in enumerate(mons) if x&m==m)
R=[row(x) for x,_ in S];n=len(S);print(n)
def solve(idx,bit):
    piv={}
    for i in idx:
        v=R[i];b=S[i][1]>>bit&1
        while v:
            h=v.bit_length()-1
            if h not in piv: piv[h]=(v,b);break
            v^=piv[h][0];b^=piv[h][1]
        if len(piv)==37:break
    if len(piv)<37: return None
    c=0
    for h in sorted(piv):
        v,b=piv[h]
        if (bin(v&c).count('1')&1)!=b: c|=1<<h
    return c
T=[0]*256
for bit in range(8):
    best=(0,0)
    for it in range(30000):
        c=solve(random.sample(range(n),n),bit)
        if c is None: continue
        s=sum((bin(R[i]&c).count('1')&1)==(S[i][1]>>bit&1) for i in range(n))
        if s>best[0]:best=(s,c)
        if it>300 and best[0]>0.9*n:break
    print(bit,best[0],n-best[0])
    for x in range(256): T[x]|=(bin(row(x)&best[1]).count('1')&1)<<bit
print(len(set(T)))
inv={v:i for i,v in enumerate(T)};msg=bytes(inv[c] for c in E['ciphertext']);print(msg,zlib.crc32(msg)==int(E['crc32']))
if zlib.crc32(msg)==int(E['crc32']):
    a6=msg.decode()+'|'+bytes(T).hex();open('a6','w').write(a6);show(7,a6)
