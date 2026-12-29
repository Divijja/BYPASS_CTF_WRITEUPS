import numpy as np
def carrier(D,spec):
    r=D['receiver.json'];raw=lambda n:np.frombuffer(base64.b64decode(D[n]['base64']),dtype='<i2').astype(np.int64)
    pil=raw('pilot.i16');sig=raw('capture.i16')
    def timing(b,p,n):
        return np.array([b+(1 if i%p==0 else 0) for i in range(1,n+1)])
    fit=[]
    for b in r['base_candidates']:
        for p in r['extra_period_candidates']:
            d=timing(b,p,len(pil));w=np.repeat([100 if i%2==0 else -100 for i in range(len(pil))],d)[:len(pil)]
            if np.array_equal(w,pil):fit.append((b,p))
    assert len(fit)==1,fit;b,p=fit[0]
    nbits=len(r['sync'])+r['payload_bytes']*2*7;d=timing(b,p,nbits*31);edge=np.concatenate([[0],np.cumsum(d)])
    cs=np.concatenate([[0],np.cumsum(sig)])
    sync=np.array([1 if c=='1' else -1 for c in r['sync']])
    codes=np.array(r['chip_candidates']);found=[]
    lo,hi=r['start_interval']
    for st in range(lo,hi+1):
        if st+edge[-1]>len(sig):break
        ch=(cs[st+edge[1:]]-cs[st+edge[:-1]]).reshape(nbits,31)
        soft=ch@codes.T
        sc=sync@soft[:len(sync)]/(np.abs(soft[:len(sync)]).sum(0)+1)
        for c in range(len(codes)):
            if abs(sc[c])>0.8:
                for mapping in(1,-1):
                    pass
                pol=1 if sc[c]>0 else -1
                bits=(soft[:,c]*pol>0).astype(int)[len(sync):]
                nc=r['payload_bytes']*2;nib=[]
                for j in range(nc):
                    w=[int(bits[k*nc+j]) for k in range(7)]
                    s=0
                    for i,v in enumerate(w):
                        if v:s^=i+1
                    if s:w[s-1]^=1
                    nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
                by=bytes(nib[i]*16+nib[i+1] for i in range(0,nc,2))
                if zlib.crc32(by[:32])==int.from_bytes(by[32:],'big'):found.append(by[:32].decode())
    assert len(set(found))==1,set(found);return found[0]
SOLVERS['Quiet Carrier: Overlapping Frames']=carrier
def pendulum(D,spec):
    o=D['sensor.json'];I=o['impulses'];n=len(I)
    x0=np.arange(o['initial_x_bounds'][0],o['initial_x_bounds'][1]+1);v0=np.arange(o['initial_v_bounds'][0],o['initial_v_bounds'][1]+1)
    dv=o['divisors'] if len(o['divisors'])>2 else list(range(o['divisors'][0],o['divisors'][1]+1))
    X,V,Dd=[a.ravel() for a in np.meshgrid(x0,v0,np.array(dv),indexing='ij')]
    x=X.copy();v=V.copy()
    for imp in I:v+=imp-x//Dd;x+=v
    fb=o['final_velocity_bounds'];sel=np.nonzero((x==o['final_position'])&(v>=fb[0])&(v<=fb[1]))[0]
    R_=o['readings'];res=[]
    for s in sel:
        xx,vv,dd=int(X[s]),int(V[s]),int(Dd[s]);tr=[xx];a,c=xx,vv
        for imp in I:c+=imp-a//dd;a+=c;tr.append(a)
        for k in range(o['clock_shifts'][0],o['clock_shifts'][1]+1):
            if any(not 0<=q['tick']+k+1<=n for q in R_):continue
            for g in o['gain_options']:
                bias,cnt=collections.Counter(q['sensor']-g*tr[q['tick']+k+1] for q in R_).most_common(1)[0]
                if cnt==len(R_)-o['corrupt_count'] and o['bias_bounds'][0]<=bias<=o['bias_bounds'][1]:
                    bad=sorted(q['tick'] for q in R_ if q['sensor']!=g*tr[q['tick']+k+1]+bias)
                    res.append('%d,%d,%d,%d,%d,%d,%d|%s'%(xx,vv,dd,c,k,g,bias,','.join(map(str,bad))))
    assert len(res)==1,(len(sel),res[:5]);return res[0]
SOLVERS['Black Pendulum: Phantom Clock']=pendulum
