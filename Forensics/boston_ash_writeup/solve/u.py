import sqlite3,json,sys,hashlib
c=sqlite3.connect(sys.argv[1])
print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())
for o,l,card in c.execute('select * from catalog'):
    d=json.loads(card);r=c.execute('select slot,part,length(body),aux from fragments where oid=? order by slot,part,rowid',(o,)).fetchall()
    short={k:(v if len(str(v))<150 else str(v)[:100]+f'...[{len(v)}]') for k,v in d.items()}
    print(o,l,json.dumps(short))
    print('    rows',len(r),'slots',len({x[0] for x in r}),'parts',sorted({x[1] for x in r})[:14],'lens',sorted({x[2] for x in r})[:8],'aux',sorted({x[3] for x in r})[:8],r[:4])
