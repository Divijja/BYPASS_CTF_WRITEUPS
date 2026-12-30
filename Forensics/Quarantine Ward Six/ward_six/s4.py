import json,itertools,zlib,sys
sys.path.insert(0,'.');from lib import *
d=json.load(open('page4.json'));E={e['name']:e['json'] for e in d['evidence']}
lex=E['compound-lexicon.json'];L=E['long-inscription.json'];ex=[(x['gloss'],x['encoded']) for x in lex['examples']]
def splits(g,w):
    for a in (2,3,4):
        for b in (2,3,4):
            c=len(w)-a-b
            if 2<=c<=4: yield (w[:a],w[a:a+b],w[a+b:])
dom0=[[s for s in splits(g,w) if all((s[i]==s[j])==(g[i]==g[j]) for i in range(3) for j in range(3))] for g,w in ex]
def compat(a,b): return a==b or not(a.startswith(b) or b.startswith(a))
def propagate(dom,assign):
    while True:
        changed=False
        cand={}
        for (g,w),D in zip(ex,dom):
            for i,ch in enumerate(g):
                s={t[i] for t in D}
                cand[ch]=s if ch not in cand else cand[ch]&s
        for ch,s in cand.items():
            if not s:return None
        fixed={c:next(iter(s)) for c,s in cand.items() if len(s)==1}
        for c,v in fixed.items():
            for c2,v2 in fixed.items():
                if c!=c2 and (v.startswith(v2) or v2.startswith(v)):return None
        for k,((g,w),D) in enumerate(zip(ex,dom)):
            N=[t for t in D if all(t[i] in cand[ch] and all((ch==c2) or compat2(t[i],v) for c2,v in fixed.items()) for i,ch in enumerate(g))
               and all(g[i]==g[j] or compat2(t[i],t[j]) for i in range(3) for j in range(i))]
            if not N:return None
            if len(N)!=len(D):dom[k]=N;changed=True
        if not changed:return cand
def compat2(a,b): return not(a.startswith(b) or b.startswith(a))
sols=[]
def search(dom):
    cand=propagate(dom,None)
    if cand is None:return
    op=[(len(s),c) for c,s in cand.items() if len(s)>1]
    if not op:
        sols.append({c:next(iter(s)) for c,s in cand.items()});return
    _,c=min(op)
    for v in sorted(cand[c]):
        nd=[[t for t in D if all(t[i]==v for i,ch in enumerate(g) if ch==c)] for (g,w),D in zip(ex,dom)]
        if all(nd):search(nd)
        if len(sols)>5:return
search([list(x) for x in dom0])
print('sols',len(sols))
print([k for k in L], {k:v for k,v in lex.items() if k!='examples'})
print(d['description'])
for S in sols:
    rev={v:k for k,v in S.items()};s=L['encoded'];out='';
    while s:
        for n in (2,3,4):
            if s[:n] in rev:out+=rev[s[:n]];s=s[n:];break
        else:raise Exception('undecodable')
    print(len(S),len(out),zlib.crc32(out.encode())==L['crc32'],out)
    if zlib.crc32(out.encode())==L['crc32']:
        order=lex.get('symbol_order') or lex.get('symbols')
        print('order',order,S)
        json.dump({'out':out,'S':S},open('s4.json','w'))
