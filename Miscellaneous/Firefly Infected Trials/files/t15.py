from t0 import *
import random,numpy as np
x=data(15);W,H=x['width'],x['height'];holes={tuple(h) for h in x['holes']}
full={(a,b) for a in range(W) for b in range(H)}-holes
pl={}
for pid,cells in x['pieces'].items():
    ax,ay=x['anchors'][pid];opts=set()
    for s in range(8):
        t=[(a,b) if s&1==0 else (-a,b) for a,b in cells]
        for _ in range(s>>1):t=[(-b,a) for a,b in t]
        for a0,b0 in t:
            c=frozenset((a-a0+ax,b-b0+ay) for a,b in t)
            if c<=full:opts.add(c)
    pl[pid]=list(opts)
sols=[]
def bt(rem,free,cur):
    if len(sols)>1:return
    if not rem:
        if not free:sols.append(dict(cur))
        return
    o={p:[c for c in pl[p] if c<=free] for p in rem}
    p=min(o,key=lambda p:len(o[p]))
    if set().union(*(c for q in o for c in o[q]))!=free:return
    cnt={}
    for q in o:
        for c in o[q]:
            for cell in c:cnt.setdefault(cell,[]).append((q,c))
    cell=min(cnt,key=lambda k:len(cnt[k]))
    cands=cnt[cell] if len(cnt[cell])<len(o[p]) else [(p,c) for c in o[p]]
    for q,c in cands:
        cur[q]=c;bt(rem-{q},free-c,cur);del cur[q]
bt(set(pl),full,{})
print(len(sols))
a1='|'.join(f"{p}:"+','.join(f'{a}.{b}' for a,b in sorted(sols[0][p],key=lambda c:(c[1],c[0]))) for p in sorted(sols[0]))
open('ans15a','w').write(a1)
obs={o['name']:o.get('json',o) for o in cases(15)[1]['observations']}
cal=obs['calibration.json'];A=obs['instrument-a.json'];B=obs['instrument-b.json']
FP=cal['feature_pairs'];perm=[]
for j in range(8):
    s=sorted((sum(p['sensor_b'][j]==p['canonical'][i] for p in FP),i) for i in range(8));assert s[-1][0]>=13;perm.append(s[-1][1])
assert len(set(perm))==8
q=cal['quantum'];lo,hi=cal['bias_bounds']
G=[(g,b) for g in cal['gain_options'] for b in range(lo,hi+1) if sum((g*c['level']+b)//q*q!=c['reading'] for c in cal['gain_calibration'])<=cal['gain_faults']]
print(G)
MA=np.array([[1]+r['features'] for r in A['rows']],float);ya=np.array([r['reading'] for r in A['rows']],float)
random.seed(0);cands=set()
for it in range(60000):
    idx=random.sample(range(48),9)
    try:w=np.linalg.solve(MA[idx],ya[idx])
    except np.linalg.LinAlgError:continue
    wr=np.rint(w)
    if np.abs(w-wr).max()<1e-6 and np.abs(wr).max()<=27 and (np.abs(MA@wr-ya)>0.5).sum()<=33:cands.add(tuple(int(v) for v in wr))
print(len(cands))
out_=[]
for w in cands:
    badA=[r['id'] for r in A['rows'] if w[0]+sum(c*f for c,f in zip(w[1:],r['features']))!=r['reading']]
    if len(badA)!=A['bad_count']:continue
    for g,b in G:
        badB=[]
        for r in B['rows']:
            f=[0]*8
            for j,i in enumerate(perm):f[i]=r['features'][j]
            m=w[0]+sum(c*v for c,v in zip(w[1:],f))
            if (g*m+b)//q*q!=r['reading']:badB.append(r['id'])
        if len(badB)==B['bad_count']:out_.append((w,g,b,badA+badB))
print([(o[0],o[1],o[2]) for o in out_])
J=lambda l:','.join(map(str,l))
w,g,b,bad=out_[0]
answer(15,[a1,f"{J(w)}|{J(perm)}|{g},{b}|{J(sorted(bad))}"])
