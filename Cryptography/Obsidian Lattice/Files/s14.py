from chain import *; from util import *
import zlib
from ortools.sat.python import cp_model
A,B=load(14)['cryptograms']
o=obs(A)['projection.json']
m=cp_model.CpModel();X=[m.NewIntVar(0,o['max_cell'],f'x{i}') for i in range(36)]
for r in range(6): m.Add(sum(X[6*r:6*r+6])==o['row_totals'][r])
for c in range(6): m.Add(sum(X[c::6])==o['column_totals'][c])
ok=[]
for q in o['measurements']:
    b=m.NewBoolVar(q['id']);e=sum(k*X[i] for i,k in enumerate(q['mask']) if k)
    m.Add(e==q['reading']).OnlyEnforceIf(b);ok.append(b)
m.Add(sum(ok)>=60-o['faults'])
s=cp_model.CpSolver();s.parameters.num_workers=8;assert s.Solve(m) in (2,4)
a1=''.join(str(s.Value(x)) for x in X)+'|'+','.join(sorted(q['id'] for q,b in zip(o['measurements'],ok) if sum(k*s.Value(X[i]) for i,k in enumerate(q['mask']))!=q['reading']))
print(a1)
o=obs(B);c=o['compound-lexicon.json'];ex=[(e['gloss'],e['encoded']) for e in c['examples']];syms=c['symbols']
def splits(g,w,D):
    out=[]
    def rec(i,pos,add):
        if i==len(g):
            if pos==len(w): out.append(add)
            return
        sy=g[i];cur=add.get(sy,D.get(sy))
        if cur:
            if w.startswith(cur,pos): rec(i+1,pos+len(cur),add)
            return
        for l in (2,3,4):
            t=w[pos:pos+l]
            if len(t)<l: break
            if any(x.startswith(t) or t.startswith(x) for x in list(D.values())+list(add.values())): continue
            rec(i+1,pos+l,{**add,sy:t})
    rec(0,0,{});return out
def search(D):
    D=dict(D)
    while True:
        best=None;ch=False
        for g,w in ex:
            if all(x in D for x in g):
                if ''.join(D[x] for x in g)!=w: return None
                continue
            sp=splits(g,w,D)
            if not sp: return None
            com=set(sp[0].items())
            for t in sp[1:]: com&=set(t.items())
            if com:
                for k,v in com:
                    if any(x.startswith(v) or v.startswith(x) for j,x in D.items() if j!=k): return None
                    D[k]=v
                ch=True
            elif best is None or len(sp)<len(best): best=sp
        if not ch: break
    if best is None: return D
    for t in best:
        r=search({**D,**t})
        if r: return r
D=search({});print(len(D))
inv={v:k for k,v in D.items()};li=o['long-inscription.json'];w=li['encoded'];msg='';i=0
while i<len(w):
    for l in (2,3,4):
        if w[i:i+l] in inv: msg+=inv[w[i:i+l]];i+=l;break
    else: raise Exception(i)
print(len(msg)==li['symbol_count'],zlib.crc32(msg.encode())==li['crc32'])
a2=msg+'|'+','.join(D[x] for x in syms);print(a2)
submit(14,[a1,a2])
