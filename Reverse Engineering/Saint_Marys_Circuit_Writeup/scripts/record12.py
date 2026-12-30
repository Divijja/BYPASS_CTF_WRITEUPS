from lib import *
G=files(12);O=G[0][1]['capture.json'];T=G[0][1]['known-experiments.json']['training']
par=lambda v:bin(v).count('1')&1
xs=[]
for t in T:
    h=0;L=[]
    for b in t['input']:x=(h<<1)|int(b);L.append(x);h=x&15
    xs.append(L)
M=[];P=[]
for c in range(3):
    e=sorted((sum((par(x&m)^q)!=int(t['output'][3*i+c]) for t,L in zip(T,xs) for i,x in enumerate(L)),m,q) for m in range(1,32) for q in(0,1))[:2];print(e);M.append(e[0][1]);P.append(e[0][2])
en=O['encoded'];n=len(en)//3;print(n,len(T[0]['output'])/len(T[0]['input']))
C={0:(0,None)}
for i in range(n):
    r=en[3*i:3*i+3];N={}
    for h,(c,p) in C.items():
        for b in(0,1):
            if i>=n-O['tail_bits'] and b:continue
            x=h*2+b;k=c+sum((par(x&M[j])^P[j])!=int(r[j]) for j in range(3));q=x&15
            if q not in N or k<N[q][0]:N[q]=(k,(b,p))
    C=N
c,p=C[0];bits=[]
while p:bits.append(p[0]);p=p[1]
bits=bits[::-1][:-4];b=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
print(c,b,zlib.crc32(b[:-4])==int.from_bytes(b[-4:],'big'))
a1=b[:-4].decode()+'|'+','.join(map(str,M))+'|'+''.join(map(str,P))
O=G[1][1]['sensor.json'];I=O['impulses'];n=len(I);R=[(q['tick'],q['sensor']) for q in O['readings']];S=[]
for d in range(O['divisors'][0],O['divisors'][1]+1):
    for fv in range(-460,461):
        x=O['final_position'];v=fv;X=[0]*n
        for t in range(n-1,-1,-1):
            X[t]=x;x-=v;v=v-I[t]+x//d
            if abs(x)>10**6:break
        if abs(x)>150 or abs(v)>50:continue
        for off in(0,1):
            for k in range(-3,4):
                for g in O['gain_options']:
                    D={t:s-g*X[t+k-off] for t,s in R if 0<=t+k-off<n}
                    b,cn=Counter(D.values()).most_common(1)[0]
                    if cn>=len(R)-O['corrupt_count']:
                        S.append(f'{x},{v},{d},{fv},{k},{g},{b}|'+','.join(map(str,sorted(t for t,s in R if D.get(t)!=b))))
print(n,S)
nxtalt(12,[[a1],S])
