import ast,base64,zlib,itertools,random
from collections import Counter
import numpy as np
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def datum(j):
    o={x['name']:x['json'] for x in j['observations']};b=o['beacon-ranges.json'];c=o['relative-control.json']
    ties=L(c['ties']);scales=L(c['scales']);need=int(c['genuine_per_pair'])
    Ms=[]
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1,-1),repeat=3):
            M=np.zeros((3,3),int)
            for r in range(3): M[r,p[r]]=s[r]
            for k in scales: Ms.append(M*k)
    T={'F0':(np.eye(3,dtype=int),np.zeros(3,int))}
    G=lambda f,v: T[f][0]@np.array(v)+T[f][1]
    while len(T)<len(L(c['frames'])):
        best=None
        for f in L(c['frames']):
            if f in T: continue
            pts=[]
            for t in ties:
                if t['a']==f and t['b'] in T: pts.append((t['a_local'],G(t['b'],t['b_local'])))
                if t['b']==f and t['a'] in T: pts.append((t['b_local'],G(t['a'],t['a_local'])))
            if not pts: continue
            l=np.array([p[0] for p in pts]);g=np.array([p[1] for p in pts])
            for M in Ms:
                off,n=Counter(map(tuple,g-l@M.T)).most_common(1)[0]
                if n>=need and (best is None or n>best[0]): best=(n,f,M,np.array(off))
        T[best[1]]=(best[2],best[3])
    badt=sorted(t['id'] for t in ties if any(G(t['a'],t['a_local'])!=G(t['b'],t['b_local'])))
    st=L(b['stations']);S=np.array([G(s['frame'],s['local']) for s in st]);r=np.array([s['squared_range'] for s in st])
    n=int(b['genuine_ranges']);lo,hi=L(b['bounds']);rng=random.Random(1)
    while True:
        q=rng.sample(range(len(st)),4);q0=q[0]
        A=np.array([2*(S[i]-S[q0]) for i in q[1:]],float)
        y=np.array([(S[i]@S[i]-r[i])-(S[q0]@S[q0]-r[q0]) for i in q[1:]],float)
        if abs(np.linalg.det(A))<.5: continue
        x=np.linalg.solve(A,y);xi=np.round(x).astype(int)
        if np.abs(x-xi).max()>1e-6 or xi.min()<lo or xi.max()>hi: continue
        ok=((S-xi)**2).sum(1)==r
        if ok.sum()==n: break
    badr=sorted(s['id'] for s,k in zip(st,ok) if not k)
    return f"{xi[0]},{xi[1]},{xi[2]}|{','.join(badt)}|{','.join(badr)}"
def rd(s): return np.frombuffer(base64.b64decode(s)[44:],'<i2').astype(float)
def card(j):
    o={x['name']:x for x in j['observations']};c=o['terminal-card.json']['json']
    tr=rd(o['training.wav']['base64']);x=rd(o['recording.wav']['base64'])
    sym=c['training_symbols'];al=c['alphabet'];T=len(tr)//len(sym);f=T/int(c['nominal_training_samples'])
    fr=L(c['nominal_frequency_candidates']);P=int(c['payload_symbols'])
    def tones(w):
        m=int(len(w)*.08);w=w[m:-m];t=np.arange(len(w))/8000
        p=np.abs(np.exp(-2j*np.pi*np.outer(np.array(fr)/f,t))@w)
        i=np.argsort(p)[-2:];return tuple(sorted(int(fr[k]) for k in i))
    book={s:tones(tr[k*T:(k+1)*T]) for k,s in enumerate(sym)}
    inv={v:k for k,v in book.items()};assert len(inv)==32,len(inv)
    n=len(c['sync'])+P+7;found=set();a0,a1=L(c['start_interval'])
    for d in L(c['actual_duration_delta_candidates']):
      for durs in ((T,T+d),(T+d,T),(T-d,T),(T,T-d)):
        for st in range(a0,a1+1,6):
            def dec(cnt):
                pos=st;s=''
                for k in range(cnt):
                    w=x[pos:pos+durs[k%2]]
                    if len(w)<durs[k%2]-20: return None
                    s+=inv.get(tones(w),'?');pos+=durs[k%2]
                return s
            if dec(6)!=c['sync']: continue
            t=dec(n)
            if not t or '?' in t: continue
            msg=t[6:6+P];crc=0
            for ch in t[6+P:]: crc=crc*32+al.index(ch)
            if zlib.crc32(msg.encode())==crc: found.add(msg)
    assert len(found)==1,found
    return found.pop()+'|'+','.join('%d/%d'%book[s] for s in al)
SOLVERS={'Relative Datum':datum,'Spectrum Card':card}
