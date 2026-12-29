import collections,hashlib
def ledger(D,spec):
    B=D['balances.json'];C=D['clearing.json'];M=D['merchant.json']
    off={}
    for r in C['clock_calibration']:off.setdefault(r['terminal'],collections.Counter())[r['raw']-r['trusted']]+=1
    off={t:c.most_common(1)[0][0] for t,c in off.items()}
    def dedup(l):
        o={}
        for e in l:
            assert o.setdefault(e['id'],e)==e
        return list(o.values())
    P=dedup(M['events']);R_=dedup(M['refunds']);K=dedup(C['credits']);rates=C['rates']
    conv=lambda r,a:(2*rates[r][0]*a+rates[r][1])//(2*rates[r][1])
    G=collections.defaultdict(lambda:([],[]))
    for p in P:G[p['terminal'],p['auth'],p['rate'],conv(p['rate'],p['minor'])][0].append(p)
    for c in K:G[c['terminal'],c['auth'],c['rate'],c['settled_minor']][1].append(c)
    bal=dict(B['opening']);match={}
    for k,(ps,cs) in G.items():
        ps.sort(key=lambda p:p['time']);cs.sort(key=lambda c:c['raw_time']);j=0
        for p in ps:
            while j<len(cs) and cs[j]['raw_time']-off[k[0]]-p['time'] not in(0,1): j+=1
            assert j<len(cs),(k,ps,cs);c=cs[j];j+=1;match[p['id']]=(p,c)
            bal[p['source']]-=p['minor'];bal[c['destination']]+=c['settled_minor']
    for r in R_:
        p,c=match[r['payment']];bal[p['source']]+=r['minor'];bal[c['destination']]-=conv(p['rate'],r['minor'])
    d=[(a,B['reported_close'][a]-bal[a]) for a in sorted(bal) if B['reported_close'][a]!=bal[a]]
    assert len(d)==11,len(d)
    return ','.join('%s:%d'%x for x in d)
SOLVERS['Copper Ledger: Split Settlement']=ledger
def expo(D,spec):
    o=D['observations.json'];p=o['p'];E=[]
    for base,y in o['calibration']:
        x=1;e=0
        while x!=y:x=x*base%p;e+=1
        E.append(e)
    a=''.join(chr(pow(c,pow(E[i%8],-1,p-1),p)) for i,c in enumerate(o['target']))
    assert hashlib.sha256(a.encode()).hexdigest()==o['answer_sha256'],a
    return a
SOLVERS['Exponent Ledger']=expo
