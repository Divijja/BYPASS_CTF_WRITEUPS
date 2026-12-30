import itertools,collections,hashlib
exec(open('nx.py').read())
e=json.load(open('n13.json',encoding='utf-8'))['evidence'][0]['json'];p=e['p']
ops={};tot=0
for L in sorted({x[0] for x in e['probes']}):
    R=[(b,a) for l,b,a in e['probes'] if l==L];best=(0,)
    for i in range(5):
      for j in range(5):
        if i==j:continue
        for (b1,a1),(b2,a2) in itertools.combinations(R,2):
            d=(b1[j]-b2[j])%p
            if not d:continue
            a=((a1[i]-b1[i])-(a2[i]-b2[i]))*pow(d,-1,p)%p
            b=(a1[i]-b1[i]-a*b1[j])%p
            if not a:continue
            sc=sum(y==[(x[k]+a*x[j]+b)%p if k==i else x[k] for k in range(5)] for x,y in R)
            if sc>best[0]:best=(sc,i,j,a,b)
    ops[L]=best[1:];tot+=12-best[0];print(L,best)
print(tot)
s=list(e['terminal'])
for c in reversed(e['program']):
    i,j,a,b=ops[c];s[i]=(s[i]-a*s[j]-b)%p
ans=','.join(map(str,s));print(ans,hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256']);submit(14,ans)
