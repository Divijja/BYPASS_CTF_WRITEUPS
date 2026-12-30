from chain import *
import itertools
B=rec(9)
o={x['name']:x['json'] for x in B[0]['observations']};c=o['capture.json'];t=o['codebook-calibration.json']['training']
def enc(n):
    d=[(n>>s)&1 for s in (3,2,1,0)];w=[0,0,d[0],0,d[1],d[2],d[3]]
    for p in (1,2,4):w[p-1]=sum(w[i] for i in range(7) if (i+1)&p)&1
    return w
T=[(enc(n),ob) for n,ob in t]
perm=[];pol=[]
for j in range(7):
    sc=sorted(((sum((w[i]^s)==ob[j] for w,ob in T),i,s) for i in range(7) for s in (0,1)),reverse=True)
    print(sc[:2],len(T));perm.append(sc[0][1]);pol.append(sc[0][2])
assert len(set(perm))==7
bits=c['bits'];N=len(bits)//7;pl=[[int(b) for b in bits[k*N:(k+1)*N]] for k in range(7)]
print(c['planes'],N,len(bits)%7)
for order in itertools.permutations(range(7)):
    ex=[None]*7
    for k,j in enumerate(order):ex[j]=pl[k]
    nib=[]
    for n in range(N):
        w=[0]*7
        for j in range(7):w[perm[j]]=ex[j][n]^pol[j]
        syn=0
        for i in range(7):
            if w[i]:syn^=i+1
        if syn:w[syn-1]^=1
        nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
    by=bytes(nib[i]*16+nib[i+1] for i in range(0,N-1,2))
    if zlib.crc32(by[:-4]).to_bytes(4,'big')==by[-4:]:
        a1=by[:-4].decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,pol));print(order,a1)
open('out/p9.txt','w').write(a1)
for x in B[1]['observations']: print(x['name'],json.dumps(x)[:2500])
print(B[1]['specification'])
