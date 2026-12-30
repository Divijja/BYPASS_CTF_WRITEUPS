import json,collections,hashlib,sys
sys.path.insert(0,'.');from lib import *
d=json.load(open('page2.json'));E={e['name']:e['json'] for e in d['evidence']}
H=E['headers.json']
print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in H.items()})
for k,v in H.items():
    if k!='headers':print(k,json.dumps(v)[:600])
for n in('amber.json','obsidian.json'):
    print(n,{k:len(v) for k,v in E[n].items()});
    for k,v in E[n].items():
        if k!='fragments':print(k,v)
off=collections.defaultdict(list)
for r in H['clock_calibration']:off[r['medium']].append(r['raw']-r['trusted'])
off={k:collections.Counter(v).most_common(1)[0] for k,v in off.items()};print(off)
def fr(n,m):
    t=collections.defaultdict(set)
    for f in E[n]['fragments']:t[f['raw_time']-off[m][0]].add(f['fragment'])
    return t
A,O=fr('amber.json','amber'),fr('obsidian.json','obsidian')
sha=lambda s:hashlib.sha256(s.encode()).hexdigest()
valid={}
for h in H['headers']:
    ca=set().union(*[A.get(h['time']+d,set()) for d in range(-2,3)])
    co=set().union(*[O.get(h['time']+d,set()) for d in range(-2,3)])
    for a in ca:
        for o in co:
            if sha(f"{h['id']}|{h['sequence']}|{h['time']}|{a+o}|{h['parent']}")==h['digest']:
                valid.setdefault(h['digest'],[]).append((h,a+o))
print('valid',len(valid))
cur=H['terminal'];ch=[]
while cur!=H['genesis']:
    h,p=valid[cur][0];ch.append((h,p));cur=h['parent']
ch=ch[::-1]
assert [h['sequence'] for h,p in ch]==list(range(42)),[h['sequence'] for h,p in ch]
ans=','.join(h['id'] for h,p in ch)+'|'+sha(''.join(p for h,p in ch));print(ans)
json.dump(ans,open('a2.json','w'))
t=openpage(3,ans);open('page3.json','w').write(t);d=json.loads(t)
print(d['description'])
for e in d['evidence']:
    j=e.get('json',e.get('text'));print('##',e['name'],len(j),json.dumps(j)[:1500])
    if isinstance(j,dict):print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in j.items()})
print('pages total',7)
