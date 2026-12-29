import json,sys,os,time,importlib,glob
from ch import dec,recs
from parts import parts
S={}
for f in sorted(glob.glob('solvers/s_*.py')):
    ns={};exec(open(f,encoding='utf8').read(),ns);S.update(ns['SOLVERS'])
ans=json.load(open('answers.json')) if os.path.exists('answers.json') else {}
prev=open('stage1.txt').read()
for k in range(1,len(recs)+1):
    p=dec(k,prev); open('rec%d.bin'%k,'wb').write(p)
    if not p.startswith(b'NRC4'): print('FLAG:',p.decode()); break
    out=[]
    for n,j in enumerate(parts(p)):
        key=f'{k}.{n}'
        if key not in ans:
            name=j.get('record')
            if name not in S:
                print('NEED solver:',k,n,name,[x.get('record') for x in parts(p)]);sys.exit()
            t=time.time(); ans[key]=S[name](j)
            for o in j.get('observations',[]):
                h=o.get('json',{}).get('answer_sha256') if isinstance(o.get('json'),dict) else None
                if h and __import__('hashlib').sha256(ans[key].encode()).hexdigest()!=h: print('HASH MISMATCH',key,ans[key]);sys.exit()
            print(key,name,f'{time.time()-t:.1f}s',ans[key][:80],flush=True)
            json.dump(ans,open('answers.json','w'))
        out.append(ans[key])
    prev='\n'.join(out)
