import ast,hashlib,collections
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def diffphase(j):
    d=j['observations'][0]['json'];N=int(d['block_samples']);k=int(d['bin']);text=d['pilot_text']
    def q(x):
        X=np.array(L(x),float).reshape(-1,N);z=X@np.exp(-2j*np.pi*k*np.arange(N)/N)
        return [int(v) for v in np.round(np.angle(z[1:]*z[:-1].conj())/(np.pi/2))%4]
    p=q(d['pilot']);assert len(p) in(len(text),len(text)-1),(len(p),len(text))
    tx=text[len(text)-len(p):];m={}
    for a,b in zip(p,tx): assert m.setdefault(a,int(b))==int(b)
    t=[m[a] for a in q(d['target'])]
    out=''.join(chr(t[i]*64+t[i+1]*16+t[i+2]*4+t[i+3]) for i in range(0,len(t),4))
    assert hashlib.sha256(out.encode()).hexdigest()==d['answer_sha256'],out
    return out
def drift(j):
    d=j['observations'][0]['json'];cal=collections.defaultdict(list)
    for r in L(d['calibration']): cal[r['device']].append((r['reference'],r['raw']))
    bl,bh=L(d['bias_bounds']);pl,ph=L(d['step_period_bounds']);par={}
    for dev,v in cal.items():
        s=[]
        for g in L(d['gain_options']):
            for p in range(pl,ph+1):
                b,n=collections.Counter(r-g*t-t//p for t,r in v).most_common(1)[0]
                if n>=len(v)-int(d['bad_per_device']) and bl<=b<=bh: s.append((n,g,b,p))
        s.sort(reverse=True);assert len(s)==1 or s[0][0]>s[1][0];par[dev]=s[0][1:]
    ev=[]
    for e in L(d['events']):
        g,b,p=par[e['device']];t0=(e['raw']-b)*p//(g*p+1)
        t=[t for t in range(t0-5,t0+6) if g*t+b+t//p==e['raw']];assert len(t)==1;ev.append((t[0],e['id']))
    ev.sort()
    return ','.join(i for _,i in ev)+'|'+';'.join('%s:%d,%d,%d'%((k,)+par[k]) for k in sorted(par))
SOLVERS={'Differential Phase':diffphase,'Drift Register':drift}
