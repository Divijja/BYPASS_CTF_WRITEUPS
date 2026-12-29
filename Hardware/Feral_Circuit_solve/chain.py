import sys,json,time,os
sys.path.insert(0,sys.argv[1])
from lib import *
from solvers import SOLVERS
cache=H+'/answers.json'
A=json.load(open(cache)) if os.path.exists(cache) else {}
prev=ANCHOR
for seq in range(1,len(rec)+1):
    qs=parse(dec(seq,prev))
    out=[]
    for n,q in enumerate(qs):
        title=q['spec'].split('\n')[0];key=f'{seq}.{n}.{title}'
        if key not in A:
            if title not in SOLVERS:
                json.dump(qs,open(H+'/pending.json','w'))
                print('NEED record',seq,'question',n,'of',len(qs),[x['spec'].split('\n')[0] for x in qs]);print(q['spec'])
                for k,v in q['data'].items():print(k,str(v)[:1500])
                sys.exit()
            t=time.time();A[key]=SOLVERS[title](q['data']);json.dump(A,open(cache,'w'))
            print(seq,n,title,f'{time.time()-t:.1f}s',flush=True)
        out.append(A[key])
    prev='\n'.join(out)
print('FINAL',dec if False else None, prev)
