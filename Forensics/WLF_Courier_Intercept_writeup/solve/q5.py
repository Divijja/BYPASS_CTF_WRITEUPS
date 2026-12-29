exec(open('chain.py').read())
d=json.loads(open('page5.json').read())['evidence'][0]['json']
devs=sorted({c['device'] for c in d['calibration']});P={}
for dv in devs:
    pts=[(c['reference'],c['raw']) for c in d['calibration'] if c['device']==dv]
    res=[]
    for g in d['gain_options']:
        for per in range(6,11):
            b,n=collections.Counter(r-g*t-t//per for t,r in pts).most_common(1)[0]
            res.append((len(pts)-n,g,b,per))
    res.sort();assert res[0][0]==5 and res[1][0]>5,res[:3];P[dv]=res[0][1:]
ev=[]
for e in d['events']:
    g,b,per=P[e['device']]
    t=[t for t in range(0,500000) if 0] if False else None
    lo,hi=-10**6,10**7
    while lo<hi:
        m=(lo+hi)//2
        if g*m+b+m//per<e['raw']: lo=m+1
        else: hi=m
    assert g*lo+b+lo//per==e['raw'],e
    ev.append((lo,e['id']))
assert len({t for t,_ in ev})==len(ev)
ans=','.join(i for _,i in sorted(ev))+'|'+';'.join('%s:%d,%d,%d'%(k,*P[k]) for k in devs)
open('ans5.txt','w').write(ans);print(ans);r=page(6,ans);print(r[:6000],len(r))
