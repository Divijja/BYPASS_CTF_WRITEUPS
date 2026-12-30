"""Runs the whole solution:  python run_all.py Quarantine_Ward_Six.sqlite

solve.py rebuilds the register (first key); then each note is opened, solved and used
as the key to the next. s1-s6.py solve notes 1-6; the rest are here and in solvers_8_21.py.
"""
import json,sys,itertools,zlib,hashlib,collections,base64,struct,re,os
from functools import lru_cache
import subprocess,io,contextlib
DB=os.path.abspath(sys.argv[1]);os.environ['QW_DB']=DB
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,'.');from lib import *
def names(d):return {e['name'] for e in d['evidence']}
def ev(d,n):return next(e['json'] for e in d['evidence'] if e['name']==n)
def use(src,fn,d):
    open(fn,'w').write(json.dumps(d))
def seating(d):
    D=ev(d,'seating.json');N=D['names'];C=D['constraints'];n=len(N)
    def ok(c,x,y):
        k,v=c['kind'],c['value'];g=abs(x-y)
        if k=='distance':return g==v
        if k=='before':return x<y
        if k=='parity':return g%2==v
        if k=='gap':return g>=v
        raise Exception('kind '+k)
    sols=[]
    def bt(pos,used):
        if len(pos)==n:sols.append(dict(pos));return
        best=None
        for a in N:
            if a in pos:continue
            opts=[s for s in range(n) if s not in used and all(ok(c,s if c['a']==a else pos[c['a']],s if c['b']==a else pos[c['b']]) for c in C if (c['a']==a and c['b'] in pos) or (c['b']==a and c['a'] in pos))]
            if best is None or len(opts)<len(best[1]):best=(a,opts)
        a,opts=best
        for s in opts:
            pos[a]=s;bt(pos,used|{s});del pos[a]
    bt({},frozenset());assert len(sols)==1,len(sols)
    return ','.join(sorted(sols[0],key=sols[0].get))
def jobshop(d):
    D=ev(d,'job-shop.json');J=D['jobs'];M=D['machines'];n=len(J)
    @lru_cache(None)
    def best(idx,jr,mr):
        res=None
        for j in range(n):
            if idx[j]<len(J[j]):
                m,dd=J[j][idx[j]];e=max(jr[j],mr[m])+dd
                v,s=best(idx[:j]+(idx[j]+1,)+idx[j+1:],jr[:j]+(e,)+jr[j+1:],mr[:m]+(e,)+mr[m+1:])
                if res is None or v<res[0]:res=(v,(j,)+s)
        return res or (max(jr),())
    v,s=best((0,)*n,(0,)*n,(0,)*M);return f"{v}|{','.join(map(str,s))}"
SOLVERS={'seating.json':seating,'job-shop.json':jobshop}
# earlier solver scripts, reused per type: (marker evidence, script, page file, answer file)
for tag,fn in (('balances.json','s1.py'),('amber.json','s2.py'),('archive-card.json','s3.py'),('compound-lexicon.json','s4.py'),('chronology.json','s5.py'),('inscriptions.json','s6.py')):
    src=open(fn).read()
    def f(d,src=src,fn=fn):
        pg=re.search(r"page\d\.json",src).group()
        s=re.sub(r"\n\s*t=openpage\(.*","",src,flags=re.S) if False else src
        cut=s.find('\nt=openpage');s=s[:cut] if cut>0 else s
        s=re.sub(r"page\d\.json",'cur.json',s);s=re.sub(r"a\d\.json|s4\.json",'ans.json',s)
        open('cur.json','w').write(json.dumps(d))
        if os.path.exists('ans.json'):os.remove('ans.json')
        g={'__name__':'x'};exec(compile(s,fn,'exec'),g)
        if fn=='s4.py':
            r=json.load(open('ans.json'));return r['out']+'|'+','.join(r['S'][c] for c in g['lex']['symbols'])
        return json.load(open('ans.json'))
    SOLVERS[tag]=f
exec(open('solvers_8_21.py').read())
subprocess.run([sys.executable,'solve.py',DB],check=True,stdout=subprocess.DEVNULL)
S=json.loads(sqlite3.connect('file:'+DB+'?mode=ro&immutable=1',uri=True).execute('select body from sealed_notes').fetchone()[0])
answers={'0':json.load(open('state.json'))['token']}
for n in range(1,len(S['pages'])+1):
    t=openpage(n,answers[str(n-1)])
    try:d=json.loads(t)
    except Exception:print('FLAG:',t);break
    open(f'note{n}.json','w').write(t)
    key=next(k for k in SOLVERS if k in names(d))
    print('solving',n,key,flush=True)
    with contextlib.redirect_stdout(io.StringIO()):a=SOLVERS[key](d)
    answers[str(n)]=a;json.dump(answers,open('answers.json','w'))
