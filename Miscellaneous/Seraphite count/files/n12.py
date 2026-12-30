import json,itertools,collections
exec(open('chain.py').read())
j=json.load(open('note12.json'))['evidence'][0]['json']
G=[tuple(p) for p in j['global']]
sc=[v for k,v in j.items() if k!='global'][0]
items=sc.items() if isinstance(sc,dict) else [(s['id'],s.get('points',s.get('cloud'))) for s in sc]
res={}
for i,pts in items:
    found=[]
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1,-1),repeat=3):
            c=collections.Counter()
            for q in pts:
                m=[s[k]*q[p[k]] for k in range(3)]
                for g in G:c[g[0]-m[0],g[1]-m[1],g[2]-m[2]]+=1
            t,n=c.most_common(1)[0]
            if n>=21: found.append(p+s+t)
    assert len(found)==1,(i,found)
    res[i]=found[0]
a=';'.join(i+':'+','.join(map(str,res[i])) for i in sorted(res));print(a)
json.dump(a,open('a12.json','w'))
unlock(13,a)
