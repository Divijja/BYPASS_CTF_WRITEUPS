import ast,base64,zlib,itertools
import numpy as np
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def tri(j):
    d=j['observations'][0]['json'];w=int(d['width']);pr=L(d['probes']);funcs=[]
    for i in range(w):
        sols=[]
        for q in (itertools.combinations(range(i),2) if i>=2 else [None]):
            A=[[1]+[x>>k&1 for k in range(i)] for x,y in pr]
            b=[((y>>i)^(x>>i)^((x>>q[0])&(x>>q[1]) if q else 0))&1 for x,y in pr]
            s=solve_mod(A,b,2)
            if s is not None: sols.append((q,s))
        assert len(sols)==1,(i,len(sols));funcs.append(sols[0])
    out=bytearray()
    for y in L(d['target']):
        x=0
        for i,(q,s) in enumerate(funcs):
            v=(y>>i&1)^s[0]
            for k in range(i): v^=s[1+k]&(x>>k&1)
            if q: v^=(x>>q[0])&(x>>q[1])&1
            x|=v<<i
        out+=x.to_bytes(3,'little')
    return out.rstrip(b'\0').decode()
def wav(s):
    d=base64.b64decode(s);i=12
    while i<len(d):
        n=int.from_bytes(d[i+4:i+8],'little')
        if d[i:i+4]==b'fmt ': ch=int.from_bytes(d[i+10:i+12],'little');fs=int.from_bytes(d[i+12:i+16],'little')
        if d[i:i+4]==b'data': x=np.frombuffer(d[i+8:i+8+n],'<i2').astype(float).reshape(-1,ch)
        i+=8+n+(n&1)
    return (x[:,0]-x[:,1])/2,fs
def bursts(x):
    nz=np.nonzero(np.abs(x)>100)[0];out=[];s=nz[0];p=nz[0]
    for n in nz[1:]:
        if n-p>40: out.append((s,p+1));s=n
        p=n
    out.append((s,p+1));return out
def choir(j):
    o={x['name']:x for x in j['observations']};c=o['receiver-card.json']['json']
    al=c['alphabet'];lo=L(c['low_nominal_hz']);hi=L(c['high_nominal_hz']);nom=L(c['nominal_pilot_samples']);N=int(c['payload_symbols'])
    p,fs=wav(o['pilot.wav']['base64']);x,_=wav(o['receiver.wav']['base64'])
    b=bursts(p);lens=[e-s for s,e in b];print('bursts',b,lens,len(x))
    r=np.mean([l/n for l,n in zip(lens,nom)])
    a0,a1=L(c['start_interval']);nsym=len(c['sync'])+N+7
    found=set()
    def mats(L_):
        m=int(L_*0.12);t=np.arange(L_-2*m)/fs
        return m,np.exp(-2j*np.pi*np.outer(np.array(lo)/r,t)),np.exp(-2j*np.pi*np.outer(np.array(hi)/r,t))
    ds=[int(round(n*r)) for n in nom]
    for order in ((0,1),(1,0)):
        ex=[nom[order[0]]*r,nom[order[1]]*r]
        M=[mats(int(e)) for e in ex]
        def dec(start,count):
            pos=float(start);s='';sc=0
            for k in range(count):
                m,A,B=M[k%2];w=x[int(round(pos))+m:int(round(pos))+m+A.shape[1]]
                if len(w)<A.shape[1]: return '',0
                u=abs(A@w);v=abs(B@w);s+=al[u.argmax()*8+v.argmax()];sc+=u.max()+v.max()
                pos+=ex[k%2]
            return s,sc/count
        cands=[(dec(s,6)[1],s) for s in range(a0,a1+1,4) if dec(s,6)[0]==c['sync']]
        for _,s in sorted(cands,reverse=True):
            t,_=dec(s,nsym)
            if not t: continue
            msg=t[6:6+N];crc=0
            for ch in t[6+N:]: crc=crc*32+al.index(ch)
            if zlib.crc32(msg.encode())==crc: found.add(msg)
    assert len(found)==1,found
    return found.pop()
SOLVERS={'Triangular Function':tri,'Phantom Choir: Detuned Pilot':choir}
