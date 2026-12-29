import ast,zlib,itertools
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def register(j):
    o={x['name']:x['json'] for x in j['observations']};d=o['compound-lexicon.json'];li=o['long-inscription.json']
    ex=L(d['examples']);lo=int(d['minimum_lexeme_length']);hi=int(d['maximum_lexeme_length']);sy=d['symbols']
    cands=[]
    for e in ex:
        g,s=e['gloss'],e['encoded'];c=[]
        for ls in itertools.product(range(lo,hi+1),repeat=len(g)):
            if sum(ls)!=len(s): continue
            p=0;m={};ok=True
            for ch,l in zip(g,ls):
                w=s[p:p+l];p+=l
                if m.setdefault(ch,w)!=w: ok=False
            if ok: c.append(m)
        cands.append(c)
    sols=[]
    def compat(m,a): 
        for k,v in m.items():
            if k in a:
                if a[k]!=v: return False
            else:
                if any(w.startswith(v) or v.startswith(w) for w in a.values()): return False
        vs=[v for k,v in m.items() if k not in a]
        return not any(x.startswith(y) or y.startswith(x) for x,y in itertools.combinations(vs,2))
    def rec(a,cands):
        if len(sols)>1: return
        cands=[[m for m in c if compat(m,a)] for c in cands]
        if any(not c for c in cands): return
        # domain propagation
        dom={}
        for c in cands:
            keys=c[0].keys()
            for k in keys:
                s={m[k] for m in c};dom[k]=dom[k]&s if k in dom else s
        if any(not v for v in dom.values()): return
        new=[[m for m in c if all(m[k] in dom[k] for k in m)] for c in cands]
        for k,v in dom.items():
            if k not in a and len(v)==1:
                w=next(iter(v))
                if not compat({k:w},a): return
                a={**a,k:w}
        open_=[c for c in new if any(k not in a for k in c[0])]
        if new!=cands: return rec(a,new)
        if not open_: sols.append(a);return
        c=min(open_,key=len)
        for m in c:
            if compat(m,a): rec({**a,**m},new)
    rec({},cands)
    assert len(sols)==1,len(sols);a=sols[0]
    inv={v:k for k,v in a.items()};t=li['encoded'];out='';p=0
    while p<len(t):
        for l in range(lo,hi+1):
            if t[p:p+l] in inv: out+=inv[t[p:p+l]];p+=l;break
        else: raise Exception('decode')
    assert len(out)==int(li['symbol_count']) and zlib.crc32(out.encode())==int(li['crc32'])
    return out+'|'+','.join(a[s] for s in sy)
SOLVERS={'Unglossed Register':register}
