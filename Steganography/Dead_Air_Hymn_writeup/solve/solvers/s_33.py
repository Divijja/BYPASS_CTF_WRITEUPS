import ast,itertools,random,hashlib
from collections import Counter
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def bus(j):
    o={x['name']:x['json'] for x in j['observations']};c=o['calibration.json'];n=int(c['registers'])
    T=[(bytes.fromhex(t['before']),L(t['instructions']),bytes.fromhex(t['exported_after'])) for t in L(c['compound_traces'])]
    cnt=[Counter() for _ in range(n)]
    for b,_,e in T:
        for k in range(n):
            for i in range(n):
                if b[i]==e[k]: cnt[k][i]+=1
    perm=[q.most_common(1)[0][0] for q in cnt];assert len(set(perm))==n,perm
    ops=sorted({i[0] for _,p,_ in T for i in p});assert len(ops)==7
    def step(r,m,a,b):
        if m=='XOR': r[a]^=b
        elif m=='ADD': r[a]=(r[a]+b)&255
        elif m=='ROL': s=b%8;r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif m=='SWAP': r[a],r[b%n]=r[b%n],r[a]
        elif m=='MIX': r[a]=(r[a]+r[b%n])&255
        elif m=='MUL': r[a]=r[a]*(b|1)&255
        else: r[a]^=r[b%n]
    sols=[]
    for p in itertools.permutations(['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']):
        m=dict(zip(ops,p))
        for b,pr,e in T:
            r=list(b)
            for op,a,x in pr: step(r,m[op],a,x)
            if any(r[perm[k]]!=e[k] for k in range(n)): break
        else: sols.append(m)
    assert len(sols)==1,len(sols);m=sols[0]
    pg=o['program.json'];t=bytes.fromhex(pg['exported_terminal']);r=[0]*n
    for k in range(n): r[perm[k]]=t[k]
    for op,a,b in reversed(L(pg['instructions'])):
        s=m[op]
        if s=='ADD': r[a]=(r[a]-b)&255
        elif s=='ROL': step(r,s,a,(8-b%8)%8)
        elif s=='MIX': r[a]=(r[a]-r[b%n])&255
        elif s=='MUL': r[a]=r[a]*pow(b|1,-1,256)&255
        else: step(r,s,a,b)
    return f"{bytes(r).hex()}|{','.join(map(str,perm))}|"+','.join(f'{k}:{m[k]}' for k in ops)
def composite(j):
    d=j['observations'][0]['json'];p=int(d['p']);pr=L(d['probes']);rng=random.Random(1);n=len(pr[0][0]);rows=[]
    for k in range(n):
        while True:
            q=rng.sample(pr,n+1);s=solve_mod([x+[1] for x,y in q],[y[k] for x,y in q],p)
            if s and sum((sum(a*b for a,b in zip(s,x+[1])))%p!=y[k] for x,y in pr)<=5: break
        rows.append(s)
    M=[r[:n] for r in rows];v=[r[n] for r in rows];out=[]
    for y in L(d['target']): out+=solve_mod(M,[(a-b)%p for a,b in zip(y,v)],p)
    while out and out[-1]==0: out.pop()
    return ''.join(map(chr,out))
SOLVERS={'Clockwork Oracle: Scrambled Register Bus':bus,'Composite Register':composite}
