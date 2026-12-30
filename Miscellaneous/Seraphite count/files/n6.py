import json,itertools
exec(open('chain.py').read())
j=json.load(open('note6.json'))['evidence'][0]['json']
combos=[list(itertools.combinations([i for i in j['items'] if i['class']==c],k)) for c,k in enumerate(j['class_counts'])]
def side(cs):
    r=[(0,0,())]
    for c in cs: r=[(m+sum(i['mass'] for i in s),f+sum(i['flux'] for i in s),ids+tuple(i['id'] for i in s)) for m,f,ids in r for s in combos[c]]
    return r
A=side([0,2]);B=side([1,3,4]);print(len(A),len(B))
idx={}
for m,f,i in A: idx.setdefault((m,f),[]).append(i)
sols=[i2+i for m,f,i in B for i2 in idx.get((j['total_mass']-m,j['total_flux']-f),[])]
print(len(sols))
a=','.join(sorted(sols[0])); json.dump(a,open('a6.json','w'))
unlock(7,a)
