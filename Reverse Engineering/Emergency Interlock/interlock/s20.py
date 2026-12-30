import itertools,hashlib
exec(open('nx.py').read())
e=json.load(open('n20.json',encoding='utf-8'))['evidence'][0]['json'];p=e['p'];ops={}
for L in sorted({x[0] for x in e['probes']}):
    R=[(x,y) for l,x,y in e['probes'] if l==L];best=(0,)
    for (x1,y1),(x2,y2) in itertools.combinations(R,2):
        if x1==x2:continue
        a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p
        sc=sum((a*x+b)%p==y for x,y in R)
        if sc>best[0]:best=(sc,a,b)
    ops[L]=best[1:];print(L,best[0],len(R))
s=e['terminal']
for c in reversed(e['program']):
    a,b=ops[c];s=(s-b)*pow(a,-1,p)%p
ans=str(s);print(ans,hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256']);submit(21,ans)
