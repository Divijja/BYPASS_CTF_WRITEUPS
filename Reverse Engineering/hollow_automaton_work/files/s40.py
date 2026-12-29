def resonance(D,spec):
    o=D['impulse-calibration.json'];r=D['shuffled-ring.json'];p=1000003
    rows=[x[1:]+[1,(y-x[0])%p] for x,y in o['trials']]
    s=ransac(rows,p,9,o['faults']);s=[v if v<p//2 else v-p for v in s];k=[1]+s[:8];b=s[8]
    y=r['samples'];N=len(y)
    for rot in range(N):
        for direction in(1,-1):
            h=list(r['history_oldest_first']);ok=True
            seq=[y[(rot+direction*i)%N] for i in range(N)]
            for v in seq:
                x=v-b-sum(k[i]*h[-i] for i in range(1,9))
                if not 0<=x<128:ok=False;break
                h.append(x)
            if ok:
                m=bytes(h[8:])
                if zlib.crc32(m)==r['message_crc32']:return m.decode()+'|'+','.join(map(str,k+[b]))
    raise Exception('resonance')
SOLVERS['Resonance Kernel']=resonance
def scans(D,spec):
    o=D['clouds.json'];G=np.array(o['global']);out=[]
    sc=o.get('scans') or o.get('secondary')
    items=[(s['id'],s['points']) for s in sc] if isinstance(sc,list) else list(sc.items())
    for sid,pts in sorted(items):
        L=np.array(pts);found=set()
        for ax in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                T=(G[:,None,:]-(L[:,list(ax)]*np.array(sg))[None,:,:]).reshape(-1,3)
                u,c=np.unique(T,axis=0,return_counts=True)
                for t in u[c>=21]:found.add(tuple(ax)+tuple(sg)+tuple(int(v) for v in t))
        assert len(found)==1,(sid,found)
        out.append('%s:'%sid+','.join(map(str,found.pop())))
    return ';'.join(out)
SOLVERS['Anonymous Scans']=scans
