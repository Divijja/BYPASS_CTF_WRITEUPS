exec(open('chain.py').read())
d=json.loads(open('page8.json').read())['evidence'][0]['json'];A=d['alphabet'];L=d['original_length']
def ed(a,b):
    r=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p=r[0];r[0]=i
        for j,y in enumerate(b,1):
            p,r[j]=r[j],min(r[j]+1,r[j-1]+1,p+(x!=y))
    return r[-1]
def near(s):
    for i in range(L):
        for c in A:
            if c!=s[i]: yield s[:i]+c+s[i+1:]
    for i in range(L):
        t=s[:i]+s[i+1:]
        for j in range(L):
            for c in A: yield t[:j]+c+t[j:]
out={}
for r in d['records']:
    C=r['copies']
    score=lambda s:sum(max(0,ed(s,c)-2)*100+ed(s,c) for c in C)
    starts=set()
    for c in C:
        if len(c)==L+1: starts|={c[:i]+c[i+1:] for i in range(len(c))}
        else: starts|={c[:i]+x+c[i:] for i in range(L) for x in A}
    cur=min(starts,key=score)
    while True:
        nx=min(near(cur),key=score)
        if score(nx)>=score(cur): break
        cur=nx
    cands=[cur]+list(near(cur))
    f=[s for s in cands if zlib.crc32(s.encode())==r['crc32'] and all(ed(s,c)<=2 for c in C)]
    if not f: print('fail',r['index'],cur,score(cur));continue
    out[r['index']]=f[0]
assert len(out)==len(d['records'])
ans=''.join(out[i] for i in sorted(out))
open('ans8.txt','w').write(ans);print(ans);r=page(9,ans);print(r[:6000],len(r))
