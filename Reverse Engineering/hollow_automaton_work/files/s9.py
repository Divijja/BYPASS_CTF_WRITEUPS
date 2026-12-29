def dendrite(D,spec):
    d=D['echo-ranges.json'];R2=collections.defaultdict(collections.Counter)
    for a,b,h in d['replicates']:R2[tuple(sorted((a,b)))][h]+=1
    cl={x:frozenset([x]) for x in d['leaves']};out=[]
    for h,a,b in sorted((c.most_common(1)[0][0],a,b) for (a,b),c in R2.items()):
        if cl[a]!=cl[b]:
            u=cl[a]|cl[b];out.append('%d:%s'%(h,','.join(sorted(u))))
            for x in u:cl[x]=u
    assert len(out)==len(d['leaves'])-1 and len({o.split(':')[0] for o in out})==len(out)
    return ';'.join(out)
SOLVERS['Hidden Dendrite']=dendrite
def residue(D,spec):
    cap={r['channel']:r['captured'] for r in D['captures.json']['records']}
    res={};mod={}
    for c in D['channel-calibration.json']['channels']:
        p=c['modulus'];T=c['test_vectors'];n=c['channel'];best=None
        for (x1,y1),(x2,y2) in itertools.combinations(T,2):
            if (x1-x2)%p==0:continue
            g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
            s=sum((g*x+b)%p==y%p for x,y in T)
            if best is None or s>best[0]:best=(s,g,b)
        assert best[0]>=len(T)-2
        res[n]=(cap[n]-best[2])*pow(best[1],-1,p)%p;mod[n]=p
    ids=sorted(res)
    for bad in itertools.combinations(ids,5):
        x,M=0,1
        for n in ids:
            if n in bad:continue
            p=mod[n]
            if M>2**150:
                if x%p!=res[n]:break
            else:
                x+=M*((res[n]-x)*pow(M,-1,p)%p);M*=p
                if M>2**150 and x>=2**150:break
        else:
            if x<2**150 and all(x%mod[n]!=res[n] for n in bad): return '%d|%s'%(x,','.join(bad))
    raise Exception('crt')
SOLVERS['Residue Chronicle']=residue
