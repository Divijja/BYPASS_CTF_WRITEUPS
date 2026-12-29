def feedalpha(D,spec):
    o=D['observations.json'];p=251;pr=o['probes']
    for P in range(5,11):
        for a in range(p):
            ks=[];miss=0
            for r in range(P):
                c_=collections.Counter((c[i]-m[i]-a*c[i-1])%p for m,c in pr for i in range(1,len(m)) if i%P==r)
                v,n=c_.most_common(1)[0];ks.append(v);miss+=sum(c_.values())-n
                if miss>3:break
            if miss>3:continue
            iv0=collections.Counter((c[0]-m[0]-ks[0])%p for m,c in pr).most_common(1)[0][0]  # a*IV
            out='';prev=None
            for i,c in enumerate(o['target']):
                out+=chr((c-ks[i%P]-(iv0 if i==0 else a*prev))%p);prev=c
            if H(out)==o['answer_sha256']:return out
    raise Exception('feedalpha')
SOLVERS['Feedback Alphabet']=feedalpha
def ghost(D,spec):
    cal=D['calibration.json'];A=D['instrument-a.json'];B=D['instrument-b.json']
    perm=[collections.Counter(i for f in cal['feature_pairs'] for i in range(8) if f['canonical'][i]==f['sensor_b'][j]).most_common(1)[0][0] for j in range(8)]
    assert sorted(perm)==list(range(8))
    q=cal['quantum'];gc=cal['gain_calibration']
    gb=[(g,b) for g in cal['gain_options'] for b in range(cal['bias_bounds'][0],cal['bias_bounds'][1]+1)
        if sum((g*r['level']+b)//q*q!=r['reading'] for r in gc)==cal['gain_faults']]
    p=1000003;rows=[[1]+r['features']+[r['reading']%p] for r in A['rows']]
    random.seed(11);seen=set();res=[]
    ev=lambda c,x:c[0]+sum(a*b for a,b in zip(c[1:],x))
    def canon(x):
        v=[0]*8
        for j in range(8):v[perm[j]]=x[j]
        return v
    for it in range(60000):
        s=solve_mod(random.sample(rows,9),p,9)
        if s is None:continue
        c=tuple(v if v<p//2 else v-p for v in s)
        if c in seen or any(abs(v)>27 for v in c):continue
        seen.add(c)
        badA=[r['id'] for r in A['rows'] if ev(c,r['features'])!=r['reading']]
        if len(badA)!=A['bad_count']:continue
        for g,b in gb:
            badB=[r['id'] for r in B['rows'] if (g*ev(c,canon(r['features']))+b)//q*q!=r['reading']]
            if len(badB)==B['bad_count']:
                res.append(','.join(map(str,c))+'|'+','.join(map(str,perm))+'|%d,%d|'%(g,b)+','.join(sorted(badA+badB)))
    assert len(res)==1,(len(seen),gb,len(res));return res[0]
SOLVERS['Ghost Instrument: Coupled Sensors']=ghost
