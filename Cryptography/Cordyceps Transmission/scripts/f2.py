import json,hashlib,zlib,sys,random
c=json.load(open('r2.json'))['cryptograms']
d=c[0]['observations'][0]['json'];S=d['symbols'];lo,hi=d['minimum_lexeme_length'],d['maximum_lexeme_length']
ex=[(e['gloss'],e['encoded']) for e in d['examples']]
L=json.load(open('r2.json'))['cryptograms'][0]['observations'][1]['json']
def ok(a,w):
    return all(not(v.startswith(w) or w.startswith(v)) for v in a.values())
def segs(g,e,a,used):
    res=[]
    def rec(i,p,new):
        if i==3:
            if p==len(e):res.append(new)
            return
        s=g[i];w=a.get(s) or new.get(s)
        if w:
            if e.startswith(w,p):rec(i+1,p+len(w),new)
            return
        for l in range(lo,hi+1):
            w=e[p:p+l]
            if len(w)<l:break
            if ok(a,w) and ok(new,w):rec(i+1,p+l,{**new,s:w})
    rec(0,0,{})
    return res
def solve(a):
    a=dict(a)
    while True:
        best=None;prog=False
        for g,e in ex:
            r=segs(g,e,a,None)
            if not r:return None
            common=set(r[0].items())
            for x in r[1:]:common&=set(x.items())
            if common:
                for k,v in common:
                    if k in a: 
                        if a[k]!=v:return None
                    else:
                        if not ok(a,v):return None
                        a[k]=v;prog=True
            elif r[0] and (best is None or len(r)<len(best)):best=r
        if not prog:break
    if best is None:return a
    for x in best:
        z=solve({**a,**x})
        if z:return z
a=solve({})
inv={v:k for k,v in a.items()}
txt='';e=L['encoded'];p=0
while p<len(e):
    for l in range(lo,hi+1):
        if e[p:p+l] in inv:txt+=inv[e[p:p+l]];p+=l;break
    else:raise Exception('x')
print(len(a),len(S),txt,len(txt)==L['symbol_count'],zlib.crc32(txt.encode())==L['crc32'])
ans1=txt+'|'+','.join(a[s] for s in S)
s=c[1]['observations'][0]['json']
pr=s['probes'];m=[]
for pb in range(8):
    cand=sorted((sum((x>>j&1)^k!=(y>>pb&1) for x,y in pr),j,k) for j in range(8) for k in (0,1))
    print(cand[:2]);m.append(cand[0][1:])
assert len({j for j,k in m})==8
out=[]
for y in s['channel']:
    x=sum(((y>>pb&1)^k)<<j for pb,(j,k) in enumerate(m))
    cw=[x>>i&1 for i in range(7)]
    syn=0
    for i in range(7):
        if cw[i]:syn^=i+1
    if syn:cw[syn-1]^=1
    out.append(cw[2]<<3|cw[4]<<2|cw[5]<<1|cw[6])
ans2=bytes(out[i]<<4|out[i+1] for i in range(0,len(out),2))
print(ans2,hashlib.sha256(ans2).hexdigest()==s['answer_sha256'])
exec(open('t.py').read().split("open('r1.json'")[0])
open('r3.json','wb').write(dec(3,(ans1+'\n').encode()+ans2))
for c in json.load(open('r3.json'))['cryptograms']:
    print(c['record'],'\n',c['specification'])
    for ob in c['observations']: t=json.dumps(ob);print(len(t),t[:900])
