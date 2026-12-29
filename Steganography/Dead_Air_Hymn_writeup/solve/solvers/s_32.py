import ast,itertools,random,hashlib
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def residue(j):
    o={x['name']:x['json'] for x in j['observations']};d=o['captures.json'];c=o['channel-calibration.json']
    cap={r['channel']:r['captured'] for r in L(d['records'])};res={}
    for ch in L(c['channels']):
        p=ch['modulus'];tv=ch['test_vectors'];f=int(c['faults_per_channel'])
        for (x1,y1),(x2,y2) in itertools.combinations(tv,2):
            if (x1-x2)%p==0: continue
            g=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-g*x1)%p
            if g and sum((g*x+b)%p!=y for x,y in tv)==f: break
        res[ch['channel']]=(p,(cap[ch['channel']]-b)*pow(g,-1,p)%p)
    keys=sorted(res);rng=random.Random(1);lim=1<<int(d['bit_limit'])
    for it in range(2000000):
        x=0;M=1
        for k in rng.sample(keys,len(keys)):
            p,r=res[k]
            x+=M*((r-x)*pow(M,-1,p)%p);M*=p
            if M>lim<<12: break
        if x<lim and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==d['sha256']:
            bad=[k for k in keys if x%res[k][0]!=res[k][1]];assert len(bad)==int(d['faults'])
            return f"{x}|{','.join(bad)}"
    raise Exception('fail')
def sever(j):
    d=j['observations'][0]['json'];n=int(d['vertices']);E=L(d['edges']);Q=L(d['quotas']);best=None
    q=[(sum(1<<v for v in g['vertices']),g['left_count']) for g in Q]
    for c in itertools.combinations(range(1,n),int(d['left_size'])-1):
        m=1|sum(1<<v for v in c)
        if any(bin(m&a).count('1')!=k for a,k in q): continue
        cost=sum(w for a,b,w in E if (m>>a^m>>b)&1)
        if best is None or cost<best[0]: best=(cost,(0,)+c)
    return f"{best[0]}|{','.join(map(str,best[1]))}"
SOLVERS={'Residue Chronicle':residue,'Balanced Severance':sever}
