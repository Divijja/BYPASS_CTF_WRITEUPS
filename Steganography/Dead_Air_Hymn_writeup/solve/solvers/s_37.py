import ast,itertools,collections,random,zlib
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def prism(j):
    o={x['name']:x['json'] for x in j['observations']};c=o['calibration.json'];cap=o['capture.json'];p=int(c['modulus']);rng=random.Random(1)
    lab=L(c['channel_labels']);f=int(c['label_faults']);perm=[]
    for k in range(6):
        n,i=max((sum(r['exported'][k]==r['canonical'][i] for r in lab),i) for i in range(6));assert n>=len(lab)-f;perm.append(i)
    assert len(set(perm))==6
    def un(e):
        r=[0]*6
        for k in range(6): r[perm[k]]=e[k]
        return r
    S=[(s['id'],s['stimulus'],un(s['exported'])) for s in L(c['samples'])];F=int(c['sample_faults']);rows=[]
    for k in range(6):
        for it in range(20000):
            q=rng.sample(S,7);s=solve_mod([x+[1] for _,x,_ in q],[y[k] for _,_,y in q],p)
            if s and sum((sum(a*b for a,b in zip(s,x+[1])))%p!=y[k] for _,x,y in S)<=F: break
        rows.append(s)
    M=[r[:6] for r in rows];v=[r[6] for r in rows]
    ap=lambda x:[(sum(a*b for a,b in zip(M[k],x))+v[k])%p for k in range(6)]
    bad=sorted(i for i,x,y in S if ap(x)!=y);assert len(bad)==F,len(bad)
    prev=L(cap['initial_feedback']);al=cap['alphabet'];out=''
    for b in L(cap['blocks']):
        y=un(b);u=solve_mod(M,[(a-c_)%p for a,c_ in zip(y,v)],p)
        out+=''.join(al[(a-c_)%p] for a,c_ in zip(u,prev));prev=y
    crc=int(cap['crc32']);t=out
    while zlib.crc32(t.encode())!=crc and t: t=t[:-1]
    assert t,out
    return t+'|'+','.join(bad)
def grammar(j):
    d=j['observations'][0]['json'];E=L(d['examples'])
    W=[e['utterance'].split() for e in E]
    M=[[('S',e['gloss'][0],e['gloss'][1]),('V',e['gloss'][2],e['gloss'][5]),('O',e['gloss'][3],e['gloss'][4])] for e in E]
    cnt=collections.Counter(w for u in W for w in u);co=collections.defaultdict(collections.Counter)
    for u,m in zip(W,M):
        for w in u:
            for x in m:
                if x[1]!='?': co[w][x]+=1
    last=None
    for it in range(20):
        new=[max(itertools.permutations(range(3)),key=lambda p:sum(co[u[p[i]]][m[i]]/cnt[u[p[i]]] for i in range(3))) for u,m in zip(W,M)]
        co=collections.defaultdict(collections.Counter)
        for u,m,p in zip(W,M,new):
            for i in range(3):
                if m[i][1]!='?': co[u[p[i]]][m[i]]+=1
        if new==last: break
        last=new
    verbs={};nouns={};pref={}
    for w,c in co.items():
        r,l,x=c.most_common(1)[0][0]
        if r=='V': verbs[w]=(l,x)
        else:
            assert nouns.setdefault(w[2:],(l,x))==(l,x);assert pref.setdefault(w[:2],r)==r
    out=[]
    for q in L(d['queries']):
        g={}
        for w in q.split():
            if w in verbs: g['V']=verbs[w]
            else: g[pref[w[:2]]]=nouns[w[2:]]
        s,sn=g['S'];v,t=g['V'];ob,on=g['O']
        out.append('-'.join([s,sn,v,ob,on,t]).lower())
    return '|'.join(out)
SOLVERS={'Prism Matrix':prism,'Sable Grammar: Fractured Dialects':grammar}
