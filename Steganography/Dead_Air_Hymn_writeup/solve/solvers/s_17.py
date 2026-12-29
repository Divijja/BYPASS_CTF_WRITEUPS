import ast,subprocess
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def proj(j):
    d=j['observations'][0]['json'];ms=L(d['measurements']);R=L(d['row_totals']);C=L(d['column_totals'])
    s=f"{d['width']} {d['height']} {d['max_cell']} {len(ms)} {d['faults']} "+' '.join(map(str,R+C))
    for m in ms: s+=' '+' '.join(map(str,m['mask']))+f" {m['reading']}"
    o=subprocess.run(['./proj.exe'],input=s,capture_output=True,text=True,timeout=500).stdout.split('\n')
    assert len(o)>2 and len(o[0])==36,o
    return o[0]+'|'+','.join(sorted(ms[int(i)]['id'] for i in o[1].split()))
def carry(j):
    d=j['observations'][0]['json'];p=int(d['p']);pr=L(d['probes'])
    def ok(a,b,S,x,y):
        for u,v in zip(x,y):
            if (a*u+b+S)%p!=v: return False
            S=(3*S+5*u+v)%p
        return True
    sol=[]
    for a in range(p):
        for b in range(p):
            x,y=pr[0];S=(y[0]-a*x[0]-b)%p
            if ok(a,b,S,x,y) and all(ok(a,b,S,x,y) for x,y in pr): sol.append((a,b,S))
    out=set()
    for a,b,S in sol:
        if not a: continue
        s=S;t=''
        for v in L(d['target']):
            u=(v-b-s)*pow(a,-1,p)%p;t+=chr(u);s=(3*s+5*u+v)%p
        out.add(t)
    assert len(out)==1,(sol,out)
    return out.pop()
SOLVERS={'Projection Calc':proj,'Carry Cipher':carry}
