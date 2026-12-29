exec(open('chain.py').read())
d=json.loads(open('page11.json').read())['evidence'][0]['json'];p=d['p']
src=open('q1.py').read();exec(src[src.index('def solve'):src.index('S=bw')])
pos={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
pts=[(pos[(a,b)],c) for a,b,c in d['shares']]
co=bw(pts,12,9)
ans=','.join(map(str,co));print(ans,sum(ev(co,x)!=y for x,y in pts),hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
open('ans11.txt','w').write(ans);r=page(12,ans);print(r[:7000],len(r))
