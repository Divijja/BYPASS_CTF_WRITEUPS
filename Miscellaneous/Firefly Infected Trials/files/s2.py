from lib import *
r=json.load(open('page02.json')) if os.path.exists('page02.json') else None
if r is None:
    e=d['first_experiment']['data']
    res=[min(F,key=lambda n:sum(F[n](t[a],t[b])!=t[9+i] for t in e['trace'])) for i,(a,b) in enumerate(e['wires'])]
    pt=dec(0,res);open('page02.json','wb').write(pt);r=json.loads(pt)
x=r['data'];res=[]
for i,op in enumerate(x['operations']):
    sc=sorted((sum(F[op](o[0][a],o[0][b])!=o[1][i] for o in x['observations']),[a,b]) for a in range(12) for b in range(a+1,12))
    print(sc[0][0],sc[1][0],end='; ');res.append(sc[0][1])
print();submit(2,res)
