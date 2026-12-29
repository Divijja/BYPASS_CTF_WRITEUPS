exec(open('chain.py').read())
d=json.loads(open('page12.json').read())['evidence'][0]['json']
inv={c:b for a,b,c in d['probes']};assert len(inv)==43
ans=','.join(str(inv[t]) for t in d['target'])
print(ans,hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
open('ans12.txt','w').write(ans);r=page(13,ans);print(r[:9000],len(r))
