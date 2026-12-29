import ast,base64,zlib,os
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def loom(j):
    d=j['observations'][0]['json'];w=int(d['width']);M=(1<<w)-1
    rl=lambda x,r:((x<<r)|(x>>(w-r)))&M
    def F(b,rule):
        l=rl(b,1);r=rl(b,w-1);o=0
        for n in range(8):
            if rule>>n&1:
                o|=(l if n&4 else l^M)&(b if n&2 else b^M)&(r if n&1 else r^M)
        return o
    cal=L(d['calibration']);sols=[]
    for rule in range(256):
        rots=None
        for c in cal:
            A,B=c['initial']
            for _ in range(c['steps']): A,B=B,A^F(B,rule)
            v={r for r in range(w) if [rl(A,r),rl(B,r)]==c['exported']}
            rots=v if rots is None else rots&v
            if not rots: break
        sols+=[(rule,r) for r in rots]
    assert len(sols)==1,sols
    rule,r=sols[0]
    A,B=[rl(x,(w-r)%w) for x in L(d['exported_terminal'])]
    for _ in range(int(d['main_steps'])): A,B=B^F(A,rule),A
    mode=int(os.environ.get('ROT','0'))
    return f"{rule},{r if not mode else (w-r)%w},{A},{B}"
def carrier(j):
    o={x['name']:x for x in j['observations']};d=o['receiver.json']['json']
    rd=lambda n:np.frombuffer(base64.b64decode(o[n]['base64']),'<i2').astype(float)
    x=rd('capture.i16');pil=rd('pilot.i16')
    codes=L(d['chip_candidates']);sync=d['sync'];a0,a1=L(d['start_interval']);PB=int(d['payload_bytes'])
    nb=len(sync)+PB*2*7;nchips=nb*31
    def bounds(b,p):
        ln=np.full(nchips,b);ln[p-1::p]+=1;return np.concatenate([[0],np.cumsum(ln)])
    tm=None
    for b in L(d['base_candidates']):
        for p in L(d['extra_period_candidates']):
            e=bounds(b,p);n=min(len(pil),e[-1]);k=np.searchsorted(e,np.arange(n),'right')-1
            if np.all(np.sign(pil[:n])==1-2*(k%2)): tm=(b,p,e)
    b,p,e=tm
    cs=np.array([1.0 if s=='1' else -1.0 for s in sync]);results=[];cand=[]
    for st in range(a0,a1+1):
        cum=np.concatenate([[0],np.cumsum(x)])
        if st+e[len(sync)*31]>len(x): break
        ch=np.diff(cum[st+e[:len(sync)*31+1]])/np.diff(e[:len(sync)*31+1])
        for ci,c in enumerate(codes):
            v=ch.reshape(len(sync),31)@np.array(c,float)
            for pol in (1,-1):
                sc=pol*(v*cs).sum()
                if np.all(pol*v*cs>0): cand.append((sc,st,ci,pol))
    cand.sort(reverse=True)
    for sc,st,ci,pol in cand[:200]:
        if st+e[-1]>len(x): continue
        cum=np.concatenate([[0],np.cumsum(x)])
        ch=np.diff(cum[st+e])/np.diff(e)
        bits=(pol*(ch.reshape(nb,31)@np.array(codes[ci],float))>0).astype(int)[len(sync):]
        N=PB*2
        nib=[]
        for r in range(N):
            w=[bits[c*N+r] for c in range(7)];syn=0
            for q,v in enumerate(w,1):
                if v: syn^=q
            if syn: w[syn-1]^=1
            nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
        by=bytes(h*16+l for h,l in zip(nib[::2],nib[1::2]))
        if zlib.crc32(by[:32])==int.from_bytes(by[32:],'big'): results.append(by[:32].decode())
    assert len(set(results))==1,(len(cand),set(results))
    return results[0]
SOLVERS={'Reversible Loom':loom,'Quiet Carrier: Overlapping Frames':carrier}
