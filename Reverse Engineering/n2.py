import json,hashlib,zlib,collections
exec(open('s.py').read())
a1=open('a1').read()
x=json.loads(dec(nb['pages'][1],a1));E={e['name']:e['json'] for e in x['evidence']}
C=E['compound-traces.json'];R=E['recording.json'];S=C['states'];I=C['input_symbols'];T=C['traces']
out={}
for t in T:
    k=(t['start'],t['inputs'][0]);assert out.setdefault(k,t['outputs'][0])==t['outputs'][0]
assert len(out)==44
nxt={}
for k in out:
    sc=collections.Counter({s:sum(out[s,t['inputs'][1]]==t['outputs'][1] for t in T if (t['start'],t['inputs'][0])==k) for s in S})
    a,b=sc.most_common(2);assert a[1]>b[1],(k,a,b);nxt[k]=a[0]
bad=collections.Counter()
for t in T:
    s=t['start'];w=[]
    for n,(i,o) in enumerate(zip(t['inputs'],t['outputs'])):
        if out[s,i]!=o:w.append(n)
        s=nxt[s,i]
    bad[(tuple(w),s==t['end'])]+=1
print(bad)
s=R['initial'];w=''
for o in R['encoded']:
    (i,)=[i for i in I if out[s,i]==o];w+=i;s=nxt[s,i]
print(s==R['terminal'],zlib.crc32(w.encode())==R['crc32'])
tb='\n'.join(f'{s},{i},{out[s,i]},{nxt[s,i]}' for s in S for i in I)
a2=w+'|'+hashlib.sha256(tb.encode()).hexdigest();open('a2','w').write(a2)
y=dec(nb['pages'][2],a2);open('p3.txt','w').write(y);print(len(y))
y=json.loads(y);print(y['description'])
for e in y['evidence']:
    v=e.get('json',e);print(e['name'],json.dumps(v)[:2000])
