import json,collections
exec(open('chain.py').read())
j=json.load(open('note18.json'))['evidence'][0]['json']
m=collections.defaultdict(list)
for a,b,h in j['replicates']:m[frozenset((a,b))].append(h)
d={}
for k,v in m.items():
    (h,n),=collections.Counter(v).most_common(1);assert n>=4,v;d[k]=h
cl={l:{l} for l in j['leaves']};out=[]
for h,k in sorted((h,sorted(k)) for k,h in d.items()):
    a,b=k
    if cl[a] is not cl[b]:
        u=cl[a]|cl[b]
        assert all(d[frozenset((x,y))]==h for x in cl[a] for y in cl[b])
        for x in u:cl[x]=u
        out.append('%d:'%h+','.join(sorted(u)))
assert len(out)==len(j['leaves'])-1
a=';'.join(out)
json.dump(a,open('a18.json','w'))
unlock(19,a)
