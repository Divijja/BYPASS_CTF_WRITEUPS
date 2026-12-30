import json,zlib,sys
sys.path.insert(0,'.');from lib import *
d=json.load(open('page6.json'));D=d['evidence'][0]['json'];A=D['alphabet'];N=D['original_length']
def dist(a,b):
    p=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        c=[i]
        for j,y in enumerate(b,1):c.append(min(p[j]+1,c[-1]+1,p[j-1]+(x!=y)))
        p=c
    return p[-1]
res={}
for r in D['records']:
    found=set()
    for cp in r['copies']:
        if len(cp)==N+1: base={cp[:i]+cp[i+1:] for i in range(len(cp))}
        elif len(cp)==N-1: base={cp[:i]+x+cp[i:] for i in range(N) for x in A}
        else: continue
        for b in base:
            for i in range(N):
                for x in A:
                    s=b[:i]+x+b[i+1:]
                    if zlib.crc32(s.encode())==r['crc32'] and all(dist(s,c)<=2 for c in r['copies']):found.add(s)
        if found:break
    assert len(found)==1,(r['index'],found)
    res[r['index']]=found.pop();print(r['index'],res[r['index']],flush=True)
ans=''.join(res[i] for i in sorted(res));json.dump(ans,open('a6.json','w'))
t=openpage(7,ans);open('page7.json','w').write(t);print('PAGE7');print(t[:3000])
