def syntax(D,spec):
    o=D['parse.json'];T=o['terminals'];n=len(T);tab={}
    root=[v for k,v in o.items() if k not in('symbols','terminals','leaf_costs','rules')]
    assert len(root)==1,o.keys();root=root[0]
    for i,t in enumerate(T):tab[i,i+1]={A:(o['leaf_costs'][A][t],'%s(%d)'%(A,t)) for A in o['symbols']}
    for l in range(2,n+1):
        for i in range(n-l+1):
            c={}
            for k in range(i+1,i+l):
                for P,L,R_,w in o['rules']:
                    if L in tab[i,k] and R_ in tab[k,i+l]:
                        a,b=tab[i,k][L],tab[k,i+l][R_];v=(a[0]+b[0]+w,'%s(%s,%s)'%(P,a[1],b[1]))
                        if P not in c or v<c[P]:c[P]=v
            tab[i,i+l]=c
    c,s=tab[0,n][root];return '%d|%s'%(c,s)
SOLVERS['Weighted Syntax']=syntax
def mesh(D,spec):
    o=D['phase-mesh.json'];p=o['modulus'];a,av=o['anchor'];E=o['readings']
    adj=collections.defaultdict(list)
    for e in E:
        adj[e['b']].append((e['a'],e['delta']));adj[e['a']].append((e['b'],-e['delta']))
    random.seed(7)
    for trial in range(200):
        ph={a:av}
        order=o['nodes'][:];random.shuffle(order)
        for it in range(60):
            ch=False
            for x in order:
                if x==a:continue
                c=collections.Counter((ph[y]+d)%p for y,d in adj[x] if y in ph)
                if c:
                    v=c.most_common(1)[0][0]
                    if ph.get(x)!=v:ph[x]=v;ch=True
            if not ch:break
        bad=sorted(e['id'] for e in E if (ph[e['b']]-ph[e['a']]-e['delta'])%p)
        if len(bad)<len(E)*0.45:break
    print('mesh bad',len(bad),len(E),trial)
    return ','.join(str(ph[x]) for x in o['nodes'])+'|'+','.join(bad)
SOLVERS['Phase Mesh']=mesh
