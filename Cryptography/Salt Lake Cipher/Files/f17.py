from ac import *; from util import *; import zlib
C=folio(17)['cryptograms']
d=C[0]['observations'][0]['json'];p=d['p'];P=d['probes']
def enc_ok(a,b,S0):
    for X,Y in P:
        S=S0
        for x,y in zip(X,Y):
            if (a*x+b+S)%p!=y: return False
            S=(3*S+5*x+y)%p
    return True
x0,y0=P[0][0][0],P[0][1][0];sols=[]
for a in range(1,p):
    c=(y0-a*x0)%p
    if any((a*X[0]+c-Y[0])%p for X,Y in P): continue
    for S in range(p):
        b=(c-S)%p
        if b and enc_ok(a,b,S): sols.append((a,b,S))
print(sols)
for a,b,S in sols:
    out=[]
    for y in d['target']:
        x=(y-b-S)*pow(a,-1,p)%p;out.append(x);S=(3*S+5*x+y)%p
    print(bytes(out))
    if check(17,0,bytes(out).rstrip(b'\0').decode()): break
o=C[1]['observations'];cap=o[0]['json'];kn=o[1]['json']
def stream(bits):
    h=0;r=[]
    for b in bits:
        x=(h<<1)|b;r.append(x);h=x&15
    return r
data=[(x,[int(c) for c in t['output'][3*i:3*i+3]]) for t in kn['training'] for i,x in enumerate(stream(map(int,t['input'])))]
M=[];Pol=[]
for ch in range(3):
    s=max((sum((bin(x&m).count('1')&1)^q==o_[ch] for x,o_ in data),m,q) for m in range(1,32) for q in (0,1))
    print(s,len(data));M.append(s[1]);Pol.append(s[2])
E=cap['encoded'];n=len(E)//3
best={0:(0,[])}
for i in range(n):
    r=[int(c) for c in E[3*i:3*i+3]];new={}
    for h,(cost,path) in best.items():
        for b in ((0,) if i>=n-cap['tail_bits'] else (0,1)):
            x=(h<<1)|b
            c=cost+sum(((bin(x&M[k]).count('1')&1)^Pol[k])!=r[k] for k in range(3))
            if x&15 not in new or c<new[x&15][0]: new[x&15]=(c,path+[b])
    best=new
cost,path=best[0];bits=path[:cap['payload_bytes']*8]
by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
print(cost,by,zlib.crc32(by[:-4]).to_bytes(4,'big')==by[-4:])
check(17,1,by[:-4].decode()+'|'+j(M)+'|'+''.join(map(str,Pol)))
