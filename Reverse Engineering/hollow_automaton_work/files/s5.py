import collections,hashlib
from ortools.sat.python import cp_model
H=lambda s:hashlib.sha256(s.encode()).hexdigest()
def logbook(D,spec):
    hd=D['headers.json'];off={}
    for r in hd['clock_calibration']: off.setdefault(r['medium'],collections.Counter())[r['raw']-r['trusted']]+=1
    fr={}
    for m in('amber','obsidian'):
        o=off[m].most_common(1)[0][0];t=collections.defaultdict(list)
        for f in D[m+'.json']['fragments']:t[f['raw_time']-o].append(f['fragment'])
        fr[m]=t
    V={}
    for h in hd['headers']:
        A=[x for d in range(-2,3) for x in fr['amber'].get(h['time']+d,[])]
        B=[x for d in range(-2,3) for x in fr['obsidian'].get(h['time']+d,[])]
        for a in A:
            for b in B:
                if H('%s|%d|%d|%s|%s'%(h['id'],h['sequence'],h['time'],a+b,h['parent']))==h['digest']:V[h['digest']]=(h,a+b)
    d=hd['terminal'];ch=[]
    for seq in range(41,-1,-1):
        h,p=V[d];assert h['sequence']==seq;ch.append((h['id'],p));d=h['parent']
    assert d==hd['genesis'];ch.reverse()
    return ','.join(i for i,p in ch)+'|'+H(''.join(p for i,p in ch))
SOLVERS['Last Logbook: Anonymous Media']=logbook
def netproj(D,spec):
    d=D['network.json'];n=len(d['nodes'])
    ex=[x for k,x in D.items() if k!='network.json']
    src=d if 'probe_tests' in d else ex[0]
    cal=src['label_calibration'];perm=[]
    for s in range(n):
        c=collections.Counter(i for a,b in cal for i in range(n) if a[i]==b[s]);perm.append(c.most_common(1)[0][0])
    assert sorted(perm)==list(range(n))
    T=src['probe_tests'];mx=src['max_corrupt_per_channel']
    m=cp_model.CpModel();E={}
    for i in range(n):
        for j in range(i+1,n):E[i,j]=E[j,i]=m.NewBoolVar('')
    for s in range(n):
        v=perm[s];oks=[]
        for t in T:
            b=m.NewBoolVar('');oks.append(b)
            m.Add(sum(t['probe'][u]*E[v,u] for u in range(n) if u!=v)==t['measured'][s]).OnlyEnforceIf(b)
        m.Add(sum(oks)>=len(T)-mx)
    S=cp_model.CpSolver();S.parameters.num_workers=8
    assert S.Solve(m) in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    ed=['%s>%s'%(d['nodes'][i],d['nodes'][j]) for i in range(n) for j in range(i+1,n) if S.Value(E[i,j])]
    return ','.join(sorted(ed))+'|'+','.join(map(str,perm))
SOLVERS['Network Projection']=netproj
