import ast
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def film(j):
    d=j['observations'][0]['json'];w=int(d['width']);img=[]
    for y,px,m in sorted(L(d['rows'])):
        r=[v^(m^17) for v in px]
        if y%2: r=r[::-1]
        img+=r
    return ''.join(d['alphabet'][img[i]%len(d['alphabet'])] for i in L(d['indices']))
def column(j):
    d=j['observations'][0]['json'];pr=L(d['probes']);B=7
    blocks=[(a[i:i+B],b[i:i+B]) for a,b in pr for i in range(0,len(a),B)]
    src=[]
    for o in range(B):
        c=[]
        for i in range(B):
            f={};ok=True
            for a,b in blocks:
                if f.setdefault(a[i],b[o])!=b[o]: ok=False;break
            if ok and len(set(f.values()))==len(f): c.append((i,f))
        assert len(c)==1,(o,len(c));src.append(c[0])
    f={}
    for i,g in src:
        for k,v in g.items(): assert f.setdefault(k,v)==v
    inv={v:k for k,v in f.items()}
    miss=[c for c in d['alphabet'] if c not in f];missv=[c for c in d['alphabet'] if c not in inv]
    if len(miss)==1: inv[missv[0]]=miss[0]
    t=d['target'];out=''
    for s in range(0,len(t),B):
        p=['?']*B
        for o in range(B): p[src[o][0]]=inv[t[s+o]]
        out+=''.join(p)
    return out[:int(d['length'])]
SOLVERS={'Serpentine Film':film,'Column Cipher':column}
