import json,itertools,zlib,sys
sys.path.insert(0,'.');from lib import *
d=json.load(open('page5.json'));D=d['evidence'][0]['json']
print(json.dumps(D['groups'])[:900]);print(set(D))
ev=D['events'];P=D['precedence']
G=D['groups']
# transitive closure -> window bounds
anc={e:set() for e in ev};desc={e:set() for e in ev}
for _ in ev:
    for a,b in P:
        anc[b]|={a}|anc[a];desc[a]|={b}|desc[b]
lo={e:len(anc[e]) for e in ev};hi={e:23-len(desc[e]) for e in ev}
doms=[]
for g in G:
    mem=sorted(g.get('members') or g.get('events') or g.get('ids'))
    S=g['slot_sum'];W=g.get('weighted',g.get('weighted_sum'));out=[]
    for t in itertools.permutations(range(24),3):
        d4=S-sum(t)
        if not 0<=d4<24 or d4 in t:continue
        q=t+(d4,)
        if sum((i+1)*x for i,x in enumerate(q))!=W:continue
        a=dict(zip(mem,q))
        if all(lo[e]<=a[e]<=hi[e] for e in mem) and all(a[x]<a[y] for y in mem for x in anc[y] if x in a):
            out.append((a,sum(1<<v for v in q)))
    doms.append(out)
print([len(x) for x in doms])
sols=[]
def ok(a,asg):
    for e,v in a.items():
        for x in anc[e]:
            if x in asg and asg[x]>=v:return False
        for y in desc[e]:
            if y in asg and asg[y]<=v:return False
    return True
def bt(doms,asg):
    if not doms:
        order=','.join(sorted(asg,key=asg.get))
        if zlib.crc32(order.encode())==D['order_crc32']:sols.append(order);print(order,flush=True)
        return
    k=min(range(len(doms)),key=lambda i:len(doms[i]))
    for a,m in doms[k]:
        na={**asg,**a};rest=[]
        for i,dm in enumerate(doms):
            if i==k:continue
            f=[(b,n) for b,n in dm if not n&m and ok(b,a)]
            if not f:break
            rest.append(f)
        else:bt(rest,na)
bt(doms,{})
assert len(set(sols))==1
json.dump(sols[0],open('a5.json','w'))
t=openpage(6,sols[0]);open('page6.json','w').write(t);d=json.loads(t)
print(d['description'])
for e in d['evidence']:
    print('##',e['name'],list(e),str(e.get('json',e))[:1800])
    j=e.get('json')
    if isinstance(j,dict):print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in j.items()})
print(len(d['evidence']))
