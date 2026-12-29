def drift(D,spec):
    d=D['clock-register.json'];cal=collections.defaultdict(list)
    for c in d['calibration']:cal[c['device']].append((c['reference'],c['raw']))
    P={}
    lo,hi=d['step_period_bounds']
    for dev,l in cal.items():
        f=[]
        for g in d['gain_options']:
            for p in range(lo,hi+1):
                b,n=collections.Counter(r-g*t-t//p for t,r in l).most_common(1)[0]
                if n==len(l)-d['bad_per_device'] and d['bias_bounds'][0]<=b<=d['bias_bounds'][1]:f.append((g,b,p))
        assert len(f)==1,(dev,f);P[dev]=f[0]
    ev=[]
    for e in d['events']:
        g,b,p=P[e['device']]
        lo_,hi_=-10**7,10**7
        while lo_<hi_:
            m=(lo_+hi_)//2
            if g*m+b+m//p<e['raw']:lo_=m+1
            else:hi_=m
        assert g*lo_+b+lo_//p==e['raw'];ev.append((lo_,e['id']))
    ev.sort();assert len({t for t,i in ev})==len(ev)
    return ','.join(i for t,i in ev)+'|'+';'.join('%s:%d,%d,%d'%((k,)+P[k]) for k in sorted(P))
SOLVERS['Drift Register']=drift
def statebus(D,spec):
    o=D['observations.json'];inv={(s,y):(x,n) for s,x,y,n in o['probes']};assert len(inv)==len(o['probes'])
    s=0;out=''
    for y in o['target']:
        x,s=inv[s,y];out+=str(x)
    assert H(out)==o['answer_sha256'];return out
SOLVERS['State Bus']=statebus
