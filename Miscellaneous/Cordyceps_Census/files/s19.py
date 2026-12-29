import sys;sys.path.insert(0,'.')
from lib import *
sys.setrecursionlimit(5000)
P=load(19)
d=P[0][2]['press.json'];al=d['alphabet'];W=d['weights'];tot=sum(W);cum=[0]
for w in W: cum.append(cum[-1]+w)
num=int(d['tag_hex'],16);den=1<<int(d['denominator_power'])
lo,wd,sc=0,1,1;out=''
for _ in range(int(d['length'])):
    # interval = [lo/sc, (lo+wd)/sc)
    v=(num*sc-lo*den)*tot//(wd*den)
    i=next(i for i in range(len(al)) if cum[i]<=v<cum[i+1]);out+=al[i]
    lo=lo*tot+wd*cum[i];wd*=W[i];sc*=tot
assert zlib.crc32(out.encode())==int(d['crc32']);a1=out
d=P[1][2]['short-reads.json'];B=P[1][2]['paired-reads.json']['bridges']
L=int(d['length']);k=int(d['k']);nd=int(d['nominal_depth'])
rc=lambda s:s.translate(str.maketrans('ACGT','TGCA'))[::-1]
C=collections.Counter(min(r,rc(r)) for r in d['reads'])
M={x:int(c/nd+0.5) for x,c in C.items() if int(c/nd+0.5)}
print('total',sum(M.values()),L)
left=dict(M);key=lambda s:min(s,rc(s))
A=d['anchor'];seq=[A];left[key(A)]-=1;sols=set();steps=0
def done():
    s=''.join(x[0] for x in seq)
    n=len(seq);km=seq
    for b in B:
        l,r,dd=b['left'],b['right'],b['start_distance']
        if not any((km[p]==l and km[(p+dd)%n]==r) or (km[p]==rc(r) and km[(p+dd)%n]==rc(l)) for p in range(n)): return
    sols.add(s)
def rec():
    global steps
    steps+=1
    if steps>3000000 or len(sols)>5: return
    if len(seq)==L:
        if seq[-1][1:]==A[:-1]: done()
        return
    while True:
        cur=seq[-1]
        nx=[cur[1:]+c for c in 'ACGT']
        nx=[x for x in nx if left.get(key(x),0)>0]
        break
    for x in nx:
        left[key(x)]-=1;seq.append(x);rec();seq.pop();left[key(x)]+=1
rec();print(len(sols),steps)
assert len(sols)==1
open('a19.txt','w').write(a1+'\n'+sols.pop())
