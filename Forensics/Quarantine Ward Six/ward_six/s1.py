import json,collections
d=json.load(open('page1.json'))
E={e['name']:e.get('json') for e in d['evidence']}
B,C,M=E['balances.json'],E['clearing.json'],E['merchant.json']
def dd(l):
    s={json.dumps(x,sort_keys=True):x for x in l};o=list(s.values())
    ids=collections.Counter(x['id'] for x in o);print(len(l),len(o),'collide',[k for k,v in ids.items() if v>1][:5]);return o
ev,cr,rf=dd(M['events']),dd(C['credits']),dd(M['refunds'])
off=collections.defaultdict(list)
for r in C['clock_calibration']:off[r['terminal']].append(r['raw']-r['trusted'])
off={k:collections.Counter(v).most_common(1)[0] for k,v in off.items()}
assert all(v[1]==5 for v in off.values()),off
R=C['rates']
conv=lambda r,a:(2*R[r][0]*a+R[r][1])//(2*R[r][1])
P=collections.defaultdict(list);Q=collections.defaultdict(list)
for p in ev:P[p['terminal'],p['auth'],p['rate'],conv(p['rate'],p['minor'])].append(p)
for c in cr:Q[c['terminal'],c['auth'],c['rate'],c['settled_minor']].append(c)
assert set(P)==set(Q)
bal=dict(B['opening']);match=collections.defaultdict(list)
for k in P:
    ps=sorted(P[k],key=lambda p:p['time']);cs=sorted(Q[k],key=lambda c:c['raw_time']-off[c['terminal']][0])
    assert len(ps)==len(cs),k
    for p,c in zip(ps,cs):
        assert c['raw_time']-off[k[0]][0]-p['time'] in(0,1),(p,c,off[k[0]])
        bal[p['source']]-=p['minor'];bal[c['destination']]+=c['settled_minor']
        match[p['id']].append((p,c))
for r in rf:
    assert len(match[r['payment']])==1,(r,match[r['payment']])
    p,c=match[r['payment']][0]
    bal[p['source']]+=r['minor'];bal[c['destination']]-=conv(p['rate'],r['minor'])
diff=[(a,B['reported_close'][a]-bal[a]) for a in sorted(bal) if B['reported_close'][a]!=bal[a]]
print(len(diff));ans=','.join(f'{a}:{v}' for a,v in diff);print(ans)
json.dump(ans,open('a1.json','w'))
import sys;sys.path.insert(0,'.');from lib import *
t=openpage(2,ans);open('page2.json','w').write(t);d=json.loads(t)
print(d['description'])
for e in d['evidence']:
    j=e.get('json',e.get('text'));print('##',e['name'],len(j),json.dumps(j)[:1500])
