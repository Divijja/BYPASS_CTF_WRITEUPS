# 02_Seattle_Subway_Echo: all solve scripts concatenated in run order (reference copy).
# The runnable split versions are in scripts/ (see scripts/run_all.sh).


# ======================= el.py =======================
import json,struct,hashlib,zlib
def recs():
    d=open('./c_ecAR.bin','rb').read();i=0;o=[]
    while i+4<=len(d):
        n=struct.unpack('>I',d[i:i+4])[0];o.append(d[i+4:i+4+n]);i+=4+n
    return o
def unlock(n,prev):
    c=recs()[n-1]
    for p in ([prev] if isinstance(prev,(str,bytes)) else ['\n'.join(prev)]):
        if isinstance(p,str):p=p.encode()
        k=hashlib.shake_256(b'EC'+struct.pack('>I',n)+p).digest(len(c))
        try:t=zlib.decompress(bytes(x^y for x,y in zip(c,k)))
        except zlib.error:return None
        open(f'./r{n}.bin','wb').write(t);return t
def parts(t):
    if t[:4]!=b'LNP3':return None
    i=4;o=[]
    while i+4<=len(t):
        n=struct.unpack('<I',t[i:i+4])[0];o.append(t[i+4:i+4+n]);i+=4+n
    return o
def load(n): return [json.loads(p) for p in parts(open(f'./r{n}.bin','rb').read())]
def sk(x,d=0,L=700):
    if isinstance(x,dict):
        for k,v in x.items():
            s=json.dumps(v)
            if len(s)<L or (isinstance(v,dict) and len(v)>40 and not print(" "*d+k,":",s[:1500])):print(" "*d+k,':',s)
            else:print(' '*d+k,':',type(v).__name__,len(v));sk(v,d+2,L)
    elif isinstance(x,list):
        for v in x[:3]:
            s=json.dumps(v)
            if len(s)<L:print(' '*d+'-',s)
            else:print(' '*d+'-',type(v).__name__,len(v));sk(v,d+2,L)
        if len(x)>3:print(' '*d+f'... {len(x)}')
    else:print(' '*d+str(x)[:4000]+('...%d'%len(x) if len(str(x))>4000 else ''))
def show(n,L=700):
    t=open(f'./r{n}.bin','rb').read();p=parts(t)
    if p is None:print(t[:3000]);return
    print('RECORD',n,len(p),'parts',[len(x) for x in p])
    for j,x in enumerate(p):
        print('=== part',j);sk(json.loads(x),0,L)

# ======================= la.py =======================
def solve(M,b,p):
    """one solution + nullspace of Mx=b mod p"""
    A=[[v%p for v in r]+[c%p] for r,c in zip(M,b)];n=len(M[0]);pv=[];r=0
    for c in range(n):
        k=next((i for i in range(r,len(A)) if A[i][c]),None)
        if k is None:continue
        A[r],A[k]=A[k],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(x-f*y)%p for x,y in zip(A[i],A[r])]
        pv.append(c);r+=1
        if r==len(A):break
    if any(A[i][n] for i in range(r,len(A))):return None,None
    x=[0]*n
    for i,c in enumerate(pv):x[c]=A[i][n]
    N=[]
    for f in range(n):
        if f in pv:continue
        v=[0]*n;v[f]=1
        for i,c in enumerate(pv):v[c]=-A[i][f]%p
        N.append(v)
    return x,N
def ev(P,x,p):
    r=0
    for c in reversed(P):r=(r*x+c)%p
    return r
def trim(a):
    a=a[:]
    while a and a[-1]==0:a.pop()
    return a
def divmodp(a,b,p):
    a=trim(a);b=trim(b);q=[0]*max(1,len(a)-len(b)+1);iv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        f=a[-1]*iv%p;s=len(a)-len(b);q[s]=f
        for i,c in enumerate(b):a[i+s]=(a[i+s]-f*c)%p
        a=trim(a)
    return q,a
def gcd(a,b,p):
    a,b=trim(a),trim(b)
    while b:a,b=b,divmodp(a,b,p)[1]
    iv=pow(a[-1],-1,p);return [c*iv%p for c in a]
def bw(P,k,E,p):
    """k coeffs, up to E errors -> poly"""
    M=[[pow(x,i,p) for i in range(k+E)]+[-y*pow(x,i,p) for i in range(E)] for x,y in P]
    s,N=solve(M,[y*pow(x,E,p) for x,y in P],p)
    if s is None:return None
    q,r=divmodp(s[:k+E],s[k+E:]+[1],p)
    return None if r else (q+[0]*k)[:k]
def mul(a,b,p):
    r=[0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):r[i+j]=(r[i+j]+x*y)%p
    return r
def sqrtp(a,p):
    a%=p
    if p<200000:return next((r for r in range(p//2+1) if r*r%p==a),None)
def psqrt(d,p):
    d=trim(d);n=(len(d)-1)//2;r=[0]*(n+1);r[n]=sqrtp(d[-1],p)
    if len(d)%2==0 or r[n] is None:return None
    iv=pow(2*r[n],-1,p)
    for i in range(n-1,-1,-1):
        s=sum(r[j]*r[n+i-j] for j in range(i+1,n) if 0<=n+i-j<=n)
        r[i]=(d[n+i]-s)*iv%p
    return r if mul(r,r,p)==d else None

# ======================= i.py =======================
import struct,numpy as np
d=open('Seattle_Subway_Echo.wav','rb').read();print(len(d),d[:12]);i=12
while i+8<=len(d):
    t,n=struct.unpack('<4sI',d[i:i+8]);b=d[i+8:i+8+n];print(t,n,b[:3000] if t!=b'data' else '')
    if t==b'fmt ':f=struct.unpack('<HHIIHH',b[:16]);print(f)
    if t==b'data':D=b
    i+=8+n+(n&1)
print('trail',d[i:][:200])
ch,bits=f[1],f[5]
if bits==16:a=np.frombuffer(D,'<i2').reshape(-1,ch)
elif bits==32:a=np.frombuffer(D,'<f4' if f[0]==3 else '<i4').reshape(-1,ch)
elif bits==24:
    q=np.frombuffer(D,np.uint8).reshape(-1,3).astype(np.int32);a=((q[:,0]|q[:,1]<<8|q[:,2]<<16)<<8>>8).reshape(-1,ch)
else:a=np.frombuffer(D,np.uint8).reshape(-1,ch).astype(int)-128
np.save('a.npy',a);print(a.shape,a.dtype,a.min(0),a.max(0),a.shape[0]/f[2]);print(a[:20])
a=a.astype(float);B=max(1,len(a)//80)
for k in range(0,len(a),B):print(k,np.sqrt((a[k:k+B]**2).mean(0)).round(3),end=' ')

# ======================= s.py =======================
import json,struct,numpy as np,hashlib,hmac,zlib
d=open('Seattle_Subway_Echo.wav','rb').read();C={};i=12
while i+8<=len(d):
    t,n=struct.unpack('<4sI',d[i:i+8]);C[t]=d[i+8:i+8+n];i+=8+n+(n&1)
cfg=json.loads(C[b'bCFG']);print(cfg['archive'],[k for k in cfg])
a=np.load('a.npy').astype(np.int64);tok=b''
for g in cfg['capture']['segments']:
    y=a[g['start_frame']:][:g['frames']]
    H=np.stack([y[0:14],y[20:34]],2);assert (H%100==0).all();H=H//100  # H[d][mic][src]
    assert not y[14:20].any() and not y[34:40].any()
    N=g['frames']-40;M=np.zeros((2*N,2*N))
    for t in range(N):
        for k in range(min(13,t)+1):M[2*t:2*t+2,2*(t-k):2*(t-k)+2]=H[k]
    Y=y[40:].ravel().astype(float)
    U,S,V=np.linalg.svd(M);r=(S>1e-9*S[0]).sum();x=V[:r].T@((U.T@Y)[:r]/S[:r]);null=V[r:]
    idx=np.array([4*k for k in range(14)]);xs=x.reshape(-1,2)
    amb=np.abs(null.reshape(-1,N,2)).max(0) if len(null) else np.zeros((N,2))
    v=xs[idx]/70
    print(g['segment'],'H0',H[0].tolist(),'det',round(np.linalg.det(H[0])),'rank',r,2*N,'cond',f'{S[0]/S[r-1]:.1e}','amb',amb[idx].max().round(3),'err',np.abs(v-v.round()).max().round(4),np.abs(M@x-Y).max().round(4),v.min(),v.max())
    if g['segment']==0:print(xs[:12].round(2).tolist())
    n=(v.round()+8).astype(int);
    if n.min()>=0 and n.max()<16: tok+=bytes(int(p*16+q) for p,q in n)
token=tok.hex();print(token)
A=cfg['archive'];key=hashlib.sha256(token.encode()).digest();c=C[b'bDAT'];no=bytes.fromhex(A['nonce'])
ks=b''.join(hmac.new(key,no+struct.pack('>I',j),hashlib.sha256).digest() for j in range(len(c)//32+1))
p=zlib.decompress((int.from_bytes(c,'big')^int.from_bytes(ks[:len(c)],'big')).to_bytes(len(c),'big'))
print(hashlib.sha256(p).hexdigest());open('arc','wb').write(p);print(len(p),p[:3000])

# ======================= t.py =======================
import struct,sys,numpy as np
d=open(sys.argv[1],'rb').read();i=12
while i+8<=len(d):
    t,n=struct.unpack('<4sI',d[i:i+8]);b=d[i+8:i+8+n];print(t,n)
    open('c_'+t.decode('latin1').strip().replace('/','_')+'.bin','wb').write(b)
    if t==b'fmt ':print(struct.unpack('<HHIIHH',b[:16]))
    elif t!=b'data':print(b[:9000] if all(9<=c<127 for c in b[:300]) else b[:100])
    i+=8+n+(n&1)
print('trail',len(d)-i)

# ======================= dm.py =======================
import numpy as np,base64,zlib,json
a=np.fromfile('c_data.bin','<i2').astype(float).reshape(-1,384);F=np.abs(np.fft.rfft(a,axis=1))
lo=F[:,12:20];hi=F[:,32:40];s=list(zip(lo.argmax(1).tolist(),hi.argmax(1).tolist()))
q=[min((np.sort(x)[-1]/np.sort(x)[-2]) for x in(l,h)) for l,h in zip(lo,hi)];print('margin',min(q))
A='ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';m=dict(zip(s[:32],A));print(len(m),s[:32])
t=''.join(m.get(x,'?') for x in s[32:]);print(t,len(t))
r=base64.b32decode(t+'='*(-len(t)%8));print(r)
c=json.loads(open('c_ecOR.bin').read())['dispatch_crc']
for v in(r,r.rstrip(b'\0')):print(v,zlib.crc32(v)==c)
open('dispatch','wb').write(r.rstrip(b'\0'))

# ======================= 1.py =======================
import sys;sys.path.insert(0,'.')
from el import *
print([len(r) for r in recs()]);print(unlock(1,open('dispatch','rb').read()) is not None);show(1)

# ======================= 1b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
A,B=load(1);e=A['observations'][0]['json'];p=e['prime'];R=e['rows'];f=e['faults'];a,b=e['numerator_degree']+f,e['denominator_degree']+f
M=[[pow(x,i,p) for i in range(a+1)]+[-y*pow(x,i,p) for i in range(b)] for x,y in R]
s,N=solve(M,[y*pow(x,b,p) for x,y in R],p);P,Q=s[:a+1],s[a+1:]+[1];g=gcd(P,Q,p)
P=divmodp(P,g,p)[0];Q=divmodp(Q,g,p)[0];bad=sorted(x for x,y in R if (ev(P,x,p)-y*ev(Q,x,p))%p);print(len(N),len(P),len(Q),len(bad))
a1=','.join(map(str,P))+'|'+','.join(map(str,Q))+'|'+','.join(map(str,bad))
e=B['observations'][0]['json'];mp=[];tot=0
for j in range(32):
    c=sorted((sum((i>>k&1)^(o>>j&1)^m for i,o in e['probes']),k,m) for k in range(32) for m in(0,1));mp.append(c[0]);tot+=c[0][0]
print(tot,len({c[1] for c in mp}))
t=b''.join(sum(((w>>j&1)^m)<<k for j,(_,k,m) in enumerate(mp)).to_bytes(4,'little') for w in e['target'])
a2=t.decode();print(t,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
json.dump([a1,a2],open('a1.json','w'));print(a1,unlock(2,[a1,a2]) is not None);show(2)

# ======================= 2b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
import random,itertools
from collections import Counter
A,B=load(2)
c=A['observations'][0]['json'];cap=A['observations'][1]['json'];p=c['modulus'];al=cap['alphabet']
pc=Counter()
for l in c['channel_labels']:
    if sorted(l['canonical'])==sorted(l['exported']) and len(set(l['canonical']))==6:pc[tuple(l['canonical'].index(v) for v in l['exported'])]+=1
print(pc.most_common(3));perm=pc.most_common(1)[0][0]
can=lambda o:[o[perm.index(i)] for i in range(6)]
S=[(s['id'],s['stimulus'],can(s['exported'])) for s in c['samples']]
random.seed(1);best=None
while True:
    t=random.sample(S,7);W=[solve([s[1]+[1] for s in t],[s[2][k] for s in t],p) for k in range(6)]
    if any(w[0] is None or w[1] for w in W):continue
    W=[w[0] for w in W];f=lambda x:[(sum(a*b for a,b in zip(w,x+[1])))%p for w in W]
    bad=[s[0] for s in S if f(s[1])!=s[2]]
    if len(bad)<=9:break
print(len(bad));prev=cap['initial_feedback'];out=''
for b in cap['blocks']:
    y=can(b);z,N=solve([w[:6] for w in W],[v-w[6] for v,w in zip(y,W)],p);assert not N
    out+=''.join(al[(u-v)%p] for u,v in zip(z,prev));prev=y
print(out,zlib.crc32(out.encode())==cap['crc32']);a1=out+'|'+','.join(sorted(bad))
e=B['observations'][0]['json'];T=e['transmitted_bits'];n=len(T);L0=e['partial_lengths'];miss=sorted(k for k,v in L0.items() if v is None)
idx=[i for l in range(4) for i in range(l,n,4)]
def bursts(w):return [(s,k) for k in e['burst_lengths'] for s in range(w[0],w[1]-k+1)]
sol=set()
for pr in set(itertools.permutations(e['erased_length_multiset'])):
    L={**L0,**dict(zip(miss,pr))};code={};v=0;pl=0
    for l,ch in sorted((l,ch) for ch,l in L.items()):
        v<<=l-pl;pl=l;code[format(v,f'0{l}b')]=ch;v+=1
    for b1 in bursts(e['burst_windows'][0]):
        for b2 in bursts(e['burst_windows'][1]):
            t=list(T)
            for s,k in(b1,b2):
                for i in range(s,s+k):t[i]='10'[int(t[i])]
            r=['']*n
            for i,b in zip(idx,t):r[i]=b
            o='';cur=''
            for b in r:
                cur+=b
                if cur in code:o+=code[cur];cur=''
                elif len(cur)>9:break
            if not cur and len(o)==e['plaintext_length'] and zlib.crc32(o.encode())==e['crc32']:
                sol.add(f'{o}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|'+','.join(f'{m}:{q}' for m,q in zip(miss,pr)))
print(sol);a2,=sol
json.dump([a1,a2],open('a2.json','w'));print(unlock(3,[a1,a2]) is not None);show(3)

# ======================= 3b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import random,numpy as np
from fractions import Fraction
A,B=load(3);c=A['observations'][0]['json'];r=A['observations'][1]['json'];T=c['trials'];random.seed(2)
X=np.array([t[0]+[1] for t in T],float);Y=np.array([t[1] for t in T],float)
while True:
    s=random.sample(range(len(T)),9)
    try:w=np.linalg.solve(X[s][:,1:],Y[s]-X[s][:,0])
    except np.linalg.LinAlgError:continue
    if abs(w-w.round()).max()<1e-6:
        w=np.r_[1,w.round()]
        if (X@w!=Y).sum()<=9:break
w=[int(v) for v in w];print(w)
y=r['samples'];n=len(y);a1=None
for k in range(n):
    h=list(r['history_oldest_first'])
    for i in range(n):
        v=y[(i+k)%n]-w[9]-sum(w[j]*h[-j] for j in range(1,9))
        if not 32<=v<127:break
        h.append(v)
    else:
        m=bytes(h[8:])
        if zlib.crc32(m)==r['message_crc32']:a1=m.decode()+'|'+','.join(map(str,w));print(k,a1)
e=B['observations'][0]['json'];W=e['weights'];S=sum(W);x=Fraction(int(e['tag_hex'],16),2**e['denominator_power']);o=''
for _ in range(e['length']):
    x*=S;q=0
    for ch,v in zip(e['alphabet'],W):
        if x<q+v:break
        q+=v
    o+=ch;x=(x-q)/v
print(o,zlib.crc32(o.encode())==e['crc32'])
json.dump([a1,o],open('a3.json','w'));print(unlock(4,[a1,o]) is not None);show(4)

# ======================= 4b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
import itertools,cmath
A,B=load(4);e=A['observations'][0]['json'];n=e['block_samples'];b=e['bin']
def ph(x):
    s=[sum(v*cmath.exp(-2j*cmath.pi*b*i/n) for i,v in enumerate(x[k:k+n])) for k in range(0,len(x),n)]
    return [round(cmath.phase(q/p)/(cmath.pi/2))%4 for p,q in zip(s,s[1:])]
print(list(zip(e['pilot_text'][1:],ph(e['pilot']))));d=ph(e['target']);a1=None
for pm in itertools.permutations(range(4)):
    m=bytes(sum(pm[d[i+j]]<<(6-2*j) for j in range(4)) for i in range(0,len(d)-3,4))
    if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a1=m.decode();print(pm,a1)
e=B['observations'][0]['json'];K={int(k):v for k,v in e['known'].items()};N=169
M=[[1 if i==k else 0 for i in range(N)] for k in K];y=list(K.values())
for q in e['parities']:
    s=set(q['cells']);M.append([int(i in s) for i in range(N)]);y.append(q['parity'])
x,ns=solve(M,y,2);a2=''.join(map(str,x));print(len(ns),zlib.crc32(a2.encode())==e['checksum'])
json.dump([a1,a2],open('a4.json','w'));print(unlock(5,[a1,a2]) is not None);show(5)

# ======================= 5b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
from collections import Counter,defaultdict
A,B=load(5);e=A['observations'][0]['json'];p=e['p'];D={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
P=[(D[a,b],y) for a,b,y in e['shares'] if (a,b) in D];print(len(P))
k,E=12,9
M=[[pow(x,i,p) for i in range(k+E)]+[-y*pow(x,i,p) for i in range(E)] for x,y in P]
s,N=solve(M,[y*pow(x,E,p) for x,y in P],p);q,r=divmodp(s[:k+E],s[k+E:]+[1],p);a1=','.join(map(str,q));print(r,a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
T=B['observations'][0]['json'];R=B['observations'][1]['json'];S,I=T['states'],T['input_symbols'];tr=T['traces']
print(B['specification']);print(Counter(len(t['inputs']) for t in tr))
o={}
for t in tr:
    assert o.setdefault((t['start'],t['inputs'][0]),t['outputs'][0])==t['outputs'][0]
print(len(o));nx={}
v=defaultdict(Counter)
for t in tr:
    if len(t['inputs'])==1:v[t['start'],t['inputs'][0]][t['end']]+=100
    else:
        for q in S:
            if o[q,t['inputs'][1]]==t['outputs'][1]:v[t['start'],t['inputs'][0]][q]+=1
m=9
for x in o:
    c=v[x].most_common(3);nx[x]=c[0][0]
    if len(c)>1 and c[0][1]<2*c[1][1]:print(x,c)
C=Counter()
for t in tr:
    q=t['start'];bad=[]
    for j,(i,w) in enumerate(zip(t['inputs'],t['outputs'])):
        if o[q,i]!=w:bad.append(j)
        q=nx[q,i]
    C[tuple(bad),q==t['end']]+=1
print(C)
def run(s):
    q=R['initial'];m=''
    for w in R['encoded']:
        c=[i for i in I if o[q,i]==w];
        if not c:return
        m+=c[0];q=nx[q,c[0]]
    return m,q
m,q=run(0);print(q==R['terminal'],zlib.crc32(m.encode())==R['crc32'])
tb='\n'.join(f'{s},{i},{o[s,i]},{nx[s,i]}' for s in S for i in I)
a2=m+'|'+hashlib.sha256(tb.encode()).hexdigest()
json.dump([a1,a2],open('a5.json','w'));print(unlock(6,[a1,a2]) is not None);show(6)

# ======================= 6b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,base64
A,B=load(6);e=A['observations'][0]['json'];al=e['alphabet'];n=len(e['pilot'])//32
P=np.array(e['pilot'],float).reshape(32,n);R=np.array(e['recording'],float).reshape(-1,n)
t=np.arange(n);W=np.array([np.exp(-2j*np.pi*(14*t/n+q*t*t/(2*n*n))) for q in range(-16,17)])
g=lambda X:abs(X@W.T).argmax(1).tolist()
gp=g(P);assert len(set(gp))==32;a1=''.join(al[gp.index(q)] for q in g(R));print(a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
c=B['observations'][0]['json'];m={}
for x in c['examples']:
    for a,b in zip(x['encoded'],base64.b32encode(bytes.fromhex(x['raw'])).decode().rstrip('=')):assert m.setdefault(a,b)==b
print(len(m));r={}
for x in B['observations'][1]['json']:
    if zlib.crc32(x['content'].encode())==x['crc32']:r[x['order']]=x['content']
t=''.join(m[ch] for k in sorted(r) for ch in r[k]);t+='='*(-len(t)%8);d=base64.b32decode(t)
print(sorted(r),len(d),c['size'],hashlib.sha256(d).hexdigest()==c['archive_sha256']);a2=d[256:304].decode();print(a2)
json.dump([a1,a2],open('a6.json','w'));print(unlock(7,[a1,a2]) is not None);show(7)

# ======================= 7b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,base64
from collections import Counter
A,B=load(7);c=A['observations'][0]['json'];L=[base64.b64decode(o['base64']) for o in A['observations'][1:]]
cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in c['calibration']];pl=[]
for j in range(8):
    t=Counter((k,a[k]^b[j]) for a,b in cal for k in range(8)).most_common(2);pl.append(t[0][0]);print(t,end=' ')
o=bytearray(8*len(L[0]))
for j,(k,m) in enumerate(pl):
    for i,v in enumerate(L[j]):o[8*i+k]=v^m
o=bytes(o[:c['size']]);print(hashlib.sha256(o).hexdigest()==c['archive_sha256']);a1=o[256:304].decode()
print(B['specification'])
e=B['observations'][0]['json'];I=e['impulses'];n=len(I);print([(r['tick'],r['sensor']) for r in e['readings']],n)
rg=lambda k:np.arange(e[k][0],e[k][1]+1)
X0,V0,D=[q.ravel() for q in np.meshgrid(rg('initial_x_bounds'),rg('initial_v_bounds'),rg('divisors'),indexing='ij')]
x,v=X0.copy(),V0.copy()
for t in range(n):v=v+I[t]-x//D;x=x+v
ok=(x==e['final_position'])&(v>=e['final_velocity_bounds'][0])&(v<=e['final_velocity_bounds'][1]);X0,V0,D,vf=X0[ok],V0[ok],D[ok],v[ok];print(len(X0))
x,v=X0.copy(),V0.copy();H=[x]
for t in range(n):v=v+I[t]-x//D;x=x+v;H.append(x)
H=np.array(H).T;R=e['readings'];res=[]
for off in(0,1):
  for k in rg('clock_shifts'):
    q=[r for r in R if 0<=r['tick']+k+off<=n];ix=[r['tick']+k+off for r in q];s=np.array([r['sensor'] for r in q])
    for g in e['gain_options']:
        b=s-g*H[:,ix];b.sort(1)
        w=len(R)-e['corrupt_count']-2
        hit=(b[:,w-1:]==b[:,:b.shape[1]-w+1])
        for i in np.nonzero(hit.any(1))[0]:
            bi=int(b[i][hit[i].argmax()]);bad=[r['tick'] for r in R if r not in q or r['sensor']!=g*H[i,r['tick']+k+off]+bi]
            res.append((len(bad),off,(int(X0[i]),int(V0[i]),int(D[i]),int(vf[i]),int(k),g,bi),sorted(bad)))
res.sort();print(res[:6])
for r in res:
    a2=','.join(map(str,r[2]))+'|'+','.join(map(str,r[3]))
    if unlock(8,[a1,a2]):json.dump([a1,a2],open('a7.json','w'));print('OK',a2);show(8);break

# ======================= 8b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import random,base64
from collections import Counter
A,B=load(8);e=A['observations'][0]['json'];w=e['width'];T=e['traces'];random.seed(3);rows=[]
def fit(j):
    eq=[(i|1<<w,o>>j&1) for i,o in T]
    while True:
        random.shuffle(eq);piv={}
        for m,b in eq:
            for q in sorted(piv,reverse=True):
                if m>>q&1:m^=piv[q][0];b^=piv[q][1]
            if m:piv[m.bit_length()-1]=(m,b)
            if len(piv)==w+1:break
        s=0
        for q in sorted(piv):
            m,b=piv[q]
            if ((m&s).bit_count()&1)^b:s|=1<<q
        if sum(((m&s).bit_count()&1)!=b for m,b in eq)<=e['max_faults_per_output_bit']:return s
rows=[fit(j) for j in range(w)]
def inv(y):
    piv={}
    for j in range(w):
        m=rows[j]&(1<<w)-1;b=(y>>j&1)^(rows[j]>>w)
        for q in sorted(piv,reverse=True):
            if m>>q&1:m^=piv[q][0];b^=piv[q][1]
        assert m;piv[m.bit_length()-1]=(m,b)
    s=0
    for q in sorted(piv):
        m,b=piv[q]
        if ((m&s).bit_count()&1)^b:s|=1<<q
    return s
a1=','.join(f'{inv(y):05x}' for y in e['capture']);print(a1)
print(B['specification']);O=B['observations'];card=O[0]['json'];tab={x['index']:Counter(x['observations']).most_common(1)[0][0] for x in O[1]['json']['witnesses']}
M=[tab[i] for i in range(95)];assert len(set(M))==95
G={}
for o in O[2:]:
    d=base64.b64decode(o['base64']);crc,sz,par=struct.unpack('>IHB',d[:7]);r=d[7:]
    if len(r)%2 or 0 in r[::2] or sum(r[::2])!=sz or max(r[1::2])>94:continue
    m=M[:];t=[]
    for c,i in zip(r[::2],r[1::2]):
        
        for _ in range(c):ch=m.pop(i);m.insert(0,ch);t.append(ch)
    n=len(t);ord_=sorted(range(n),key=lambda i:(t[i],i))
    for p in range(n):
        q=p;s=[]
        for _ in range(n):q=ord_[q];s.append(t[q])
        s=bytes(s)
        if zlib.crc32(s)==crc and s[2:3]==b'|':
            G.setdefault(int(s[:2]),{}).setdefault((s,crc,par),[]).append(o['name']);break
print({k:[(x[0][:20],hex(x[1]),x[2],len(v)) for x,v in g.items()] for k,g in sorted(G.items())})
ch=[]
def rec(i,prev,acc):
    if i==card['parts']:
        if prev==card['terminal_crc32']:ch.append(acc)
        return
    for (s,c,p) in G.get(i,{}):
        if i==0 or p==prev&255:rec(i+1,c,acc+[s])
rec(0,0,[]);print(len(ch))
for c in ch:
    a2=b''.join(s[3:] for s in c).decode()
    print([hashlib.sha256(z).hexdigest()==card['archive_sha256'] for z in(b''.join(c),a2.encode(),b'\n'.join(c))])
    if unlock(9,[a1,a2]):json.dump([a1,a2],open('a8.json','w'));print('OK');show(9);break

# ======================= 9b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
from collections import Counter
A,B=load(9);e=A['observations'][0]['json'];mp=[]
for j in range(8):
    c=sorted((sum((a>>k&1)^(b>>j&1)^m for a,b in e['probes']),k,m) for k in range(8) for m in(0,1));mp.append(c[0]);print(c[:2],end=' ')
nb=[]
for w in e['channel']:
    l=sum(((w>>j&1)^m)<<k for j,(_,k,m) in enumerate(mp));s=0
    for i in range(1,8):
        if l>>(i-1)&1:s^=i
    if s:l^=1<<(s-1)
    nb.append(sum((l>>(q-1)&1)<<(3-z) for z,q in enumerate((3,5,6,7))))
a1=''
for t in (bytes(a<<4|b for a,b in zip(nb[::2],nb[1::2])),bytes(b<<4|a for a,b in zip(nb[::2],nb[1::2]))):
    if hashlib.sha256(t).hexdigest()==e['answer_sha256']:a1=t.decode()
print(a1)
e=B['observations'][0]['json'];p=257;n=17;K=Counter()
circ=lambda v:[[v[(i-j)%n] for j in range(n)] for i in range(n)]
for x,y in e['probes']:
    s,N=solve(circ(x),y,p)
    if s and not N:K[tuple(s)]+=1
print(K.most_common(2));k=K.most_common(1)[0][0];o=[]
for t in e['target']:o+=solve(circ(k),t,p)[0]
a2=bytes(o).rstrip(b'\0');print(a2,hashlib.sha256(a2).hexdigest()==e['answer_sha256']);a2=a2.decode()
json.dump([a1,a2],open('a9.json','w'));print(unlock(10,[a1,a2]) is not None);show(10)

# ======================= 10b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
from collections import Counter
import itertools
from math import prod
A,B=load(10);c=A['observations'][0]['json'];R=[]
def aff(T,p):
    k=Counter()
    for (x,y),(u,v) in itertools.combinations(T,2):
        if (x-u)%p:
            g=(y-v)*pow(x-u,-1,p)%p;k[g,(y-g*x)%p]+=1
    return k.most_common(1)[0]
cp={r['channel']:r['captured'] for r in c['records']}
for ch in A['observations'][1]['json']['channels']:
    p=ch['modulus'];(g,b),n=aff(ch['test_vectors'],p);assert n==55
    R.append((ch['channel'],p,(cp[ch['channel']]-b)*pow(g,-1,p)%p))
X=set();F=prod(r[1] for r in R)
for bad in itertools.combinations(range(24),5):
    K=[r for i,r in enumerate(R) if i not in bad];M=prod(r[1] for r in K)
    x=sum(r[2]*(M//r[1])*pow(M//r[1],-1,r[1]) for r in K)%M
    if x<1<<150:X.add((x,tuple(R[i][0] for i in bad)))
print(X);(x,bd),=X;print(hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==c['sha256']);a1=f'{x}|'+','.join(sorted(bd))
e=B['observations'][0]['json'];m=B['observations'][1]['json'];ps=[]
for p in range(e['prime_interval'][0],e['prime_interval'][1]+1):
    if all(p%q for q in range(2,258)) and sum((a*b+z)%p==r for a,b,z,r in e['register_tests'])>=16:ps.append(p)
print(ps);p,=ps;(g,b),n=aff(e['tag_calibration'],p);print(g,b,n);gi=pow(g,-1,p)
W=[((r['tag']-b)*gi%p,*r['pair']) for r in m['rows']];d=m['degree'];E=m['corrupted_pairs']
S=bw([(x,(u+v)%p) for x,u,v in W],d+1,E,p);Q=bw([(x,u*v%p) for x,u,v in W],2*d+1,E,p)
q=mul(S,S,p);D=[(a-4*z)%p for a,z in zip(q,Q)];r=psqrt(D,p);h=pow(2,-1,p);r=(r+[0]*9)[:d+1]
f=sorted([[(a+z)*h%p for a,z in zip(S,r)],[(a-z)*h%p for a,z in zip(S,r)]])
bad=sorted(x for x,u,v in W if sorted((u,v))!=sorted(ev(k,x,p) for k in f));print(len(bad))
J=lambda v:','.join(map(str,v));a2=f'{p},{g},{b}|{J(f[0])}|{J(f[1])}|{J(bad)}'
json.dump([a1,a2],open('a10.json','w'));print(a2,unlock(11,[a1,a2]) is not None);show(11)

# ======================= 11b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import base64,numpy as np
A,B=load(11);O=A['observations'];G={}
for o in O:
    if 'json' in o:C=o['json'];print(o);continue
    d=base64.b64decode(o['base64']);s,pc,n,c=struct.unpack('>HIHI',d[:12]);q=0;r=b''
    if len(d)-12!=n:continue
    for v in d[12:]:q=v^q^((pc^s*41)&255);r+=bytes([q])
    if zlib.crc32(r)==c:G[s,pc]=(c,r)
out=b'';pc=0;s=0
while (s,pc) in G:pc,r=G[s,pc];out+=r;s+=1
print(s,len(out),hashlib.sha256(out).hexdigest(),pc);a1=out[256:304].decode();print(a1)
e=B['observations'][0]['json'];n=e['block_samples'];f=lambda k:np.abs(np.fft.rfft(np.array(e[k],float).reshape(-1,n),axis=1))[:,e['bins']]
def pat(F):return [tuple(np.nonzero(v>v.max()*.35)[0].tolist()) for v in F]
P,T=pat(f('pilot')),pat(f('target'));print(len(set(P)),sorted(map(len,P)));a2=''.join(e['alphabet'][P.index(t)] if t in P else '?' for t in T)
print(a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
json.dump([a1,a2],open('a11.json','w'));print(unlock(12,[a1,a2]) is not None);show(12)

# ======================= 12b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
import random
from collections import Counter
A,B=load(12);e=A['observations'][0]['json'];p=e['modulus'];K=e['order'];T=e['traces'];random.seed(1)
def go(c,s,n):
    s=list(s)
    for _ in range(n):s.append(sum(a*b for a,b in zip(c,s[::-1]))%p)
    return s[K:]
while True:
    t=random.sample(T,K);c,N=solve([x[:K][::-1] for x in t],[x[K] for x in t],p)
    if N or c is None:continue
    if all(sum(a!=b for a,b in zip(go(c,x[:K],7),x[K:]))==1 for x in T[:6]):break
print(Counter(sum(a!=b for a,b in zip(go(c,x[:K],7),x[K:])) for x in T))
J=lambda v:','.join(map(str,v));a1=J(c)+'|'+J(go(c,e['terminal_seed'],32));print(a1)
e=B['observations'][0]['json'];p=e['modulus'];N=e['nodes'];R=e['readings'];a0,v0=e['anchor'];D={}
for r in R:D[r['a'],r['b']]=r['delta'];D[r['b'],r['a']]=-r['delta']%p
X={}
for n in N:
    if n==a0:X[n]=v0;continue
    X[n]=(v0+Counter([(D[a0,k]+D[k,n])%p for k in N if k not in(a0,n)]+[D[a0,n]]).most_common(1)[0][0])%p
for _ in range(5):
    for n in N[1:]:X[n]=Counter((X[k]+D[k,n])%p for k in N if k!=n).most_common(1)[0][0]
bad=sorted(r['id'] for r in R if (X[r['b']]-X[r['a']]-r['delta'])%p);print(len(bad),e['faults'])
a2=J(X[n] for n in N)+'|'+J(bad)
json.dump([a1,a2],open('a12.json','w'));print(unlock(13,[a1,a2]) is not None);show(13)

# ======================= 13b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import numpy as np,base64
A,B=load(13);e=A['observations'][0]['json'];c=e['probes'];src=[];mp={}
I=[a[i:i+7] for a,b in c for i in range(0,len(a),7)];O=[b[i:i+7] for a,b in c for i in range(0,len(b),7)]
def ok(j,k,m):
    m=dict(m);r={v:u for u,v in m.items()}
    for x,y in zip(I,O):
        if m.setdefault(x[k],y[j])!=y[j] or r.setdefault(y[j],x[k])!=x[k]:return None
    return m
def rec(j,used,m):
    if j==7:yield used,m;return
    for k in range(7):
        if k not in used:
            q=ok(j,k,m)
            if q:yield from rec(j+1,used+[k],q)
a1=None
for pm,m in rec(0,[],{}):
    r={v:u for u,v in m.items()};t=e['target'];o=''
    for i in range(0,len(t),7):
        b=[None]*7
        for j,k in enumerate(pm):b[k]=r.get(t[i+j],'?')
        o+=''.join(b)
    print(pm,len(m),o)
    if hashlib.sha256(o[:e['length']].encode()).hexdigest()==e['answer_sha256']:a1=o[:e['length']]
print(a1);print(B['specification'])
g={o['name']:o for o in B['observations']};S=np.frombuffer(base64.b64decode(g['capture.i16']['base64']),'<i2').astype(float);P=np.frombuffer(base64.b64decode(g['pilot.i16']['base64']),'<i2')
rc=g['receiver.json']['json'];print({k:v for k,v in rc.items() if k!='chip_candidates'})
ed=np.nonzero(np.diff(np.sign(P)))[0];runs=np.diff(np.r_[-1,ed,len(P)-1]);print(len(S),runs.tolist())
w=(1+0)*0
nb=16+rc['payload_bytes']*14;nc=nb*31
res=[]
sy=np.array([1 if c=='1' else -1 for c in rc['sync']])
for base in rc['base_candidates']:
  for per in rc['extra_period_candidates']:
    L=np.array([base+(1 if (i+1)%per==0 else 0) for i in range(nc)]);tot=L.sum()
    for ci,ch in enumerate(rc['chip_candidates']):
        chips=np.repeat((sy[:,None]*np.array(ch)[None]).ravel(),L[:16*31]);n=len(chips)
        cc=np.array([S[s:s+n]@chips/n for s in range(rc['start_interval'][0],rc['start_interval'][1]+1)]);i=abs(cc).argmax();res.append((abs(cc[i]),cc[i],base,per,ci,int(i),int(tot)))
res.sort(reverse=True);print(res[:8]);a2=None
for _,sg,base,per,ci,st,tot in res[:6]:
    if st+tot>len(S):continue
    L=np.array([base+(1 if (i+1)%per==0 else 0) for i in range(nc)]);E=np.r_[0,np.cumsum(L)];ch=np.repeat(np.tile(rc['chip_candidates'][ci],nb),L)*S[st:st+tot]*np.sign(sg)
    cs=np.r_[0,np.cumsum(ch)][E[::31]];b=(np.diff(cs)>0).astype(int);pl=b[16:].reshape(7,-1).T
    o=[];err=0
    for w in pl:
        w=w.copy();s=0
        for i in range(7):
            if w[i]:s^=i+1
        if s:w[s-1]^=1;err+=1
        o.append(int(w[2]*8+w[4]*4+w[5]*2+w[6]))
    m=bytes(x<<4|y for x,y in zip(o[::2],o[1::2]));good=zlib.crc32(m[:32])==int.from_bytes(m[32:],'big');print(m,err,good,b[:16])
    if good:a2=m[:32].decode()
json.dump([a1,a2],open('a13.json','w'));print(unlock(14,[a1,a2]) is not None);show(14)

# ======================= 14b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import numpy as np
A,B=load(14);e=A['observations'][0]['json'];l=A['observations'][1]['json'];sy=e['symbols'];X=e['examples']
M=np.array([[x['gloss'].count(s) for s in sy] for x in X],float);y=np.array([len(x['encoded']) for x in X],float)
L,_,rk,_=np.linalg.lstsq(M,y,rcond=None);L={s:int(round(v)) for s,v in zip(sy,L)};print(rk,L,abs(M@np.array(list(L.values()))-y).max())
D={}
for x in X:
    i=0
    for s in x['gloss']:
        w=x['encoded'][i:i+L[s]];i+=L[s]
        assert D.setdefault(s,w)==w
R={v:k for k,v in D.items()};o='';c=''
for ch in l['encoded']:
    c+=ch
    if c in R:o+=R[c];c=''
print(o,c,len(o)==l['symbol_count'],zlib.crc32(o.encode())==l['crc32']);a1=o+'|'+','.join(D[s] for s in sy)
g={o['name']:o['json'] for o in B['observations']};T=g['known-experiments.json']['training'];E=g['capture.json'];mk=[]
par=lambda v:v.bit_count()&1
P=[]
for t in T:
    h=0
    for i,b in enumerate(t['input']):
        x=h<<1|int(b);h=x&15;P.append((x,[int(q) for q in t['output'][3*i:3*i+3]]))
for j in range(3):
    c=sorted((sum(par(x&m)^p!=q[j] for x,q in P),m,p) for m in range(1,32) for p in(0,1));print(c[:2],len(P));mk.append(c[0][1:])
out=[[par(x&m)^p for m,p in mk] for x in range(32)];enc=list(map(int,E['encoded']))
st={0:(0,())};n=len(enc)//3
st={0:(0,None)}
for i in range(n):
    r=enc[3*i:3*i+3];ns={}
    for h,(c,p) in st.items():
        for b in(0,1):
            if i>=n-E['tail_bits'] and b:continue
            x=h<<1|b;d=c+sum(u!=v for u,v in zip(out[x],r))
            if x&15 not in ns or d<ns[x&15][0]:ns[x&15]=(d,(b,p))
    st=ns
d,p=st[0];bits=[]
while p:bits.append(p[0]);p=p[1]
bits=bits[::-1];m=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,E['payload_bytes']*8,8))
print(d,m,zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big'))
a2=m[:-4].decode()+'|'+','.join(str(x[0]) for x in mk)+'|'+''.join(str(x[1]) for x in mk)
json.dump([a1,a2],open('a14.json','w'));print(unlock(15,[a1,a2]) is not None);show(15)

# ======================= 15b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from collections import Counter
A,B=load(15);e=A['observations'][0]['json'];p=257;C=Counter()
for i,(x,y) in enumerate(e['probes']):
    for u,v in e['probes'][i+1:]:
        if (x[0]-u[0])%p:C[(y[0]-v[0])*pow(x[0]-u[0],-1,p)%p]+=1
print(C.most_common(2));a=C.most_common(1)[0][0];C=Counter()
for x,y in e['probes']:
    r=(y[0]-a*x[0])%p;q=(y[1]-a*x[1]-5*x[0]-y[0])%p;S=(q-r)*pow(2,-1,p)%p;C[(r-S)%p,S]+=1
print(C.most_common(2));b,S0=C.most_common(1)[0][0]
S=S0;bad=0
for x,y in e['probes']:
    S=S0
    for u,v in zip(x,y):
        z=(a*u+b+S)%p;bad+=z!=v;S=(3*S+5*u+z)%p
S=S0;o=[]
for y in e['target']:
    x=(y-b-S)*pow(a,-1,p)%p;o.append(x);S=(3*S+5*x+y)%p
a1=bytes(o).decode();print(bad,a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
print(B['specification']);cap=B['observations'][0]['json'];K=B['observations'][1]['json']
def enc(n):
    c=[0]*8;c[3],c[5],c[6],c[7]=n>>3&1,n>>2&1,n>>1&1,n&1;c[1]=c[3]^c[5]^c[7];c[2]=c[3]^c[6]^c[7];c[4]=c[5]^c[6]^c[7];return c[1:]
mp=[]
for j in range(7):
    c=sorted((sum(enc(n)[k]^m!=o[j] for n,o in K['training']),k,m) for k in range(7) for m in(0,1));print(c[:2],end='');mp.append(c[0][1:])
w=cap['word_count'];tag={t['tag']:t['actual_plane'] for t in K['plane_tags']};pl={tag[t]:cap['bits'][i*w:(i+1)*w] for i,t in enumerate(cap['planes'])}
nb=[]
for i in range(w):
    c=[0]*7
    for j,(k,m) in enumerate(mp):c[k]=int(pl[j][i])^m
    s=0
    for q in range(7):
        if c[q]:s^=q+1
    if s:c[s-1]^=1
    nb.append(c[2]*8+c[4]*4+c[5]*2+c[6])
m=bytes(x<<4|y for x,y in zip(nb[::2],nb[1::2]));print(m,zlib.crc32(m[:-4])==int.from_bytes(m[-4:],'big'))
a2=m[:-4].decode()+'|'+','.join(str(x[0]) for x in mp)+'|'+''.join(str(x[1]) for x in mp)
json.dump([a1,a2],open('a15.json','w'));print(unlock(16,[a1,a2]) is not None);show(16)

# ======================= 16b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import random,itertools,numpy as np
A,B=load(16);e=A['observations'][0]['json'];random.seed(1)
mo=[()]+[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
f=[sum(all(x>>i&1 for i in m)<<k for k,m in enumerate(mo)) for x in range(256)]
T=e['examples'];an=[]
for j in range(8):
    eq=[(f[x],y>>j&1) for x,y in T];best=(999,0)
    for _ in range(400):
        random.shuffle(eq);pv={}
        for m,b in eq:
            for q in sorted(pv,reverse=True):
                if m>>q&1:m^=pv[q][0];b^=pv[q][1]
            if m:pv[m.bit_length()-1]=(m,b)
            if len(pv)==37:break
        s=0
        for q in sorted(pv):
            m,b=pv[q]
            if ((m&s).bit_count()&1)^b:s|=1<<q
        best=min(best,(sum(((m&s).bit_count()&1)!=b for m,b in eq),s))
    an.append(best)
print([b[0] for b in an]);P=[sum(((f[x]&s).bit_count()&1)<<j for j,(_,s) in enumerate(an)) for x in range(256)];print(len(set(P)))
m=bytes(P.index(c) for c in e['ciphertext']);print(m,zlib.crc32(m)==e['crc32']);a1=m.decode()+'|'+bytes(P).hex()
e=B['observations'][0]['json'];R=e['rows'];F=np.array([r['features'] for r in R],float);Y=np.array([r['output'] for r in R],float);rs=np.random.default_rng(1);sol=set()
for i,j in itertools.combinations(range(6),2):
    X=np.c_[np.ones(len(R)),F,F[:,i]*F[:,j]]
    for _ in range(1500):
        s=rs.choice(len(R),8,replace=False)
        try:w=np.linalg.solve(X[s],Y[s])
        except np.linalg.LinAlgError:continue
        w=w.round()
        if abs(w).max()<=15 and w[7] and (X@w!=Y).sum()<=14:sol.add((i,j,tuple(map(int,w)),tuple(sorted(R[k]['id'] for k in np.nonzero(X@w!=Y)[0]))))
print(sol);(i,j,w,b),=sol;a2=f'{i},{j}|'+','.join(map(str,w))+'|'+','.join(b)
json.dump([a1,a2],open('a16.json','w'));print(unlock(17,[a1,a2]) is not None);show(17)

# ======================= 17b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
from la import *
import base64
from functools import lru_cache
A,B=load(17);O=A['observations'];card=O[0]['json'];G={}
for o in O[1:]:
    d=base64.b64decode(o['base64']);h,q=d[:8],d[8:]
    for rv in 'AB':
        pt,od,n,c=struct.unpack('<BBHI',h) if rv=='A' else (lambda c,o,p,n:(p,o,n,c))(*struct.unpack('>IBBH',h))
        if n!=len(q) or n%2:continue
        k=(pt^(od*29))&255;r=bytes(v^k for v in q);cn,vl=(r[::2],r[1::2]) if rv=='A' else (r[1::2],r[::2])
        if 0 in cn:continue
        z=b'';l=0;t=bytearray()
        for a,b in zip(cn,vl):
            for _ in range(a):l^=b;t.append(l)
        if zlib.crc32(bytes(t))==c:G.setdefault((od,pt),{})[c]=bytes(t)
N=card['blocks'];print(sum(map(len,G.values())))
@lru_cache(None)
def cnt(i,c):
    if i==N:return int(c==card['terminal_crc32'])
    return sum(cnt(i+1,k) for k in G.get((i%8,c&255),{}))
print('chains',cnt(0,0));a1=None
def rec(i,c,acc):
    global a1
    if a1 is not None:return
    if i==N:
        z=b''.join(acc)
        if hashlib.sha256(z).hexdigest()==card['archive_sha256']:a1=z
        return
    for k,t in G.get((i%8,c&255),{}).items():
        if cnt(i+1,k):rec(i+1,k,acc+[t])
if cnt(0,0)<2000000:rec(0,0,[])
print(a1 and (len(a1),a1[:100]));print(B['specification'])
e=B['observations'][0]['json'];p=e['modulus'];d=7;E=e['bad_pairs']
W=[(r['x'],*r['unordered_pair']) for r in e['rows'] if r.get('unordered_pair')];print(len(W),e['rows'][:1])
S=bw([(x,(u+v)%p) for x,u,v in W],d+1,E,p)
if S is None:print('S fail')
Q=None
# product: 15 coeffs, erasures: known-good after sum decoding
gd=[(x,u,v) for x,u,v in W if (u+v)%p==ev(S,x,p)];print(len(gd))
Q,_=solve([[pow(x,i,p) for i in range(15)] for x,u,v in gd],[u*v%p for x,u,v in gd],p)
r=psqrt([(a-4*z)%p for a,z in zip(mul(S,S,p),Q)],p);r=(r+[0]*8)[:8];h=pow(2,-1,p)
f=sorted([[(a+z)*h%p for a,z in zip(S,r)],[(a-z)*h%p for a,z in zip(S,r)]])
bad=sorted(x for x,u,v in W if sorted((u,v))!=sorted(ev(k,x,p) for k in f));print(len(bad))
J=lambda v:','.join(map(str,v));a2=f'{J(f[0])}|{J(f[1])}|{J(bad)}'
a1=a1.decode()
json.dump([a1,a2],open('a17.json','w'));print(unlock(18,[a1,a2]) is not None);show(18)

# ======================= 18b.py =======================
import sys;sys.path.insert(0,'.')
from el import *
import base64,numpy as np
A,B=load(18);print(B['specification']);e=A['observations'][0]['json'];al=e['alphabet'];n=e['original_length']
def anc(c):
    b=[]
    if len(c)==n-1:b=[c[:i]+a+c[i:] for i in range(n) for a in al]
    elif len(c)==n+1:b=[c[:i]+c[i+1:] for i in range(n+1)]
    s=set()
    for w in set(b):
        for i in range(n):
            for a in al:s.add(w[:i]+a+w[i+1:])
    return s
def ed(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        q=[i]
        for j,y in enumerate(b,1):q.append(min(p[j]+1,q[-1]+1,p[j-1]+(x!=y)))
        p=q
    return p[-1]
o={}
for r in e['records']:
    cs=sorted(r['copies'],key=lambda c:-len(c));s=anc(cs[0])&anc(cs[1])
    h=[w for w in s if zlib.crc32(w.encode())==r['crc32'] and all(ed(w,c)<=2 for c in cs)];assert len(h)==1,h;o[r['index']]=h[0]
a1=''.join(o[i] for i in sorted(o));print(a1)
g={x['name']:x for x in B['observations']};c=g['terminal-card.json']['json']
wav=lambda k:np.frombuffer(base64.b64decode(g[k]['base64'])[44:],'<i2').astype(float)
T,R=wav('training.wav'),wav('recording.wav');d=len(T)//32;fac=d/c['nominal_training_samples'];print(len(T),d,fac,len(R))
F=np.array(c['nominal_frequency_candidates']);sp=lambda x,f:abs(np.exp(-2j*np.pi*np.outer(F/f,np.arange(len(x)))/8000)@x)/len(x)
def cb(f):
    code={};q=0
    for i,s in enumerate(c['training_symbols']):
        m=sp(T[i*d:(i+1)*d],f);k=np.sort(m)[::-1];q+=k[:2].sum()-k[2:4].sum();code[s]=tuple(sorted(F[m.argsort()[-2:]].tolist()))
    return q,code
cand=[(cb(f)[0],f) for f in (fac,1/fac,1)];print(cand);f=max(cand)[1];code=cb(f)[1];print(len(set(code.values())),code)
# cumulative tone sums over recording
t=np.arange(len(R));Z=np.array([np.r_[0,np.cumsum(R*np.exp(-2j*np.pi*q/f*t/8000))] for q in F]);ix={int(q):i for i,q in enumerate(F)}
ab=c['alphabet'];CI=np.array([[ix[code[s][0]],ix[code[s][1]]] for s in ab]);nz=c['payload_symbols'];ns=6+nz+7
def E(a,b):
    m=abs(Z[:,b]-Z[:,a])/(b-a);return m[CI[:,0]]+m[CI[:,1]]
res=[]
for base in sorted({d,640,round(640*f),round(640/f)}|set(range(560,720,2))):
  for dl in c['actual_duration_delta_candidates']:
    for od in(0,1):
      L=[base+(dl if i%2==od else 0) for i in range(ns)];tot=sum(L)
      for st in range(0,601,20):
        if st+tot>len(R)+5:break
        p=st;q=0
        for i,s in enumerate(c['sync']):
            q+=E(p,p+L[i])[ab.index(s)];p+=L[i]
        res.append((q,base,dl,od,st))
res.sort(reverse=True);print(res[:5]);a2=None
for q,base,dl,od,st0 in res[:300]:
  for st in range(max(0,st0-20),st0+21,10):
    L=[base+(dl if i%2==od else 0) for i in range(ns)];P=st+np.r_[0,np.cumsum(L)]
    if P[-1]>len(R):continue
    m=''.join(ab[E(P[i],P[i+1]).argmax()] for i in range(ns))
    v=0
    for ch in m[-7:]:v=v*32+ab.index(ch)
    if zlib.crc32(m[6:6+nz].encode())==v:a2=m[6:6+nz]+'|'+','.join('%d/%d'%code[s] for s in ab);print('CRC ok',base,dl,od,st,m);break
  if a2:break
json.dump([a1,a2],open('a18.json','w'));t=unlock(19,[a1,a2]);print(t)
