def lexicon(D,spec):
    ex=[(e['gloss'],e['encoded']) for e in D['compound-lexicon.json']['examples']];L=D['long-inscription.json']
    def splits(g,s,d):
        out=[]
        for a in range(2,5):
            for b in range(2,5):
                c=len(s)-a-b
                if not 2<=c<=4:continue
                m={};ok=True
                for ch,w in zip(g,(s[:a],s[a:a+b],s[a+b:])):
                    cur=d.get(ch,m.get(ch))
                    if cur is None:
                        if any(v.startswith(w) or w.startswith(v) for v in itertools.chain(d.values(),m.values())):ok=False;break
                        m[ch]=w
                    elif cur!=w:ok=False;break
                if ok:out.append(m)
        return out
    sols=[]
    def bt(d,rem):
        if len(sols)>1:return
        best=None
        for i in rem:
            sp=splits(*ex[i],d)
            if not sp:return
            if best is None or len(sp)<len(best[1]):
                best=(i,sp)
                if len(sp)==1:break
        if best is None:sols.append(d);return
        for m in best[1]:bt({**d,**m},[i for i in rem if i!=best[0]])
    bt({},list(range(len(ex))))
    syms=D['compound-lexicon.json'].get('symbols') or D['compound-lexicon.json'].get('alphabet')
    assert sols and syms,(len(sols),D['compound-lexicon.json'].keys())
    res=set()
    for d in sols:
        inv={v:k for k,v in d.items()};s=L['encoded'];o='';
        while s:
            w=next((s[:n] for n in(2,3,4) if s[:n] in inv),None)
            if not w:break
            o+=inv[w];s=s[len(w):]
        if not s and len(o)==L['symbol_count'] and zlib.crc32(o.encode())==L['crc32']:res.add(o+'|'+','.join(d[c] for c in syms))
    assert len(res)==1,(len(sols),res);return res.pop()
SOLVERS['Unglossed Register']=lexicon
def split(D,spec):
    o=D['observations.json'];p=o['p']
    f=bw([(x,(y-pow(x,9,p))%p) for x,y in o['observations']],p,8,5)+[1]
    a=','.join(str(x) for x in range(p) if sum(v*pow(x,i,p) for i,v in enumerate(f))%p==0)
    assert H(a)==o['answer_sha256'];return a
SOLVERS['Split Codeword']=split
