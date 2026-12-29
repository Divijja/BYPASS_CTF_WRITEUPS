import itertools
names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
def step(r,n,a,b,inv=False):
    if n=='XOR': r[a]^=b&255
    elif n=='ADD': r[a]=(r[a]+(-b if inv else b))&255
    elif n=='ROL':
        k=(-b if inv else b)%8;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255
    elif n=='SWAP': r[a],r[b]=r[b],r[a]
    elif n=='MIX': r[a]=(r[a]+(-r[b] if inv else r[b]))&255
    elif n=='MUL':
        m=(b|1)&255;r[a]=(r[a]*(pow(m,-1,256) if inv else m))&255
    else: r[a]^=r[b]
def solve_vm(traces,ops,n):
    """traces: (before bytes, [(op,a,b)], exported bytes). returns opcode map, export perm"""
    exp=[bytes(t[2][s] for t in traces) for s in range(n)]
    def run(f,T):
        st=[]
        for bef,ins,_ in T:
            r=list(bef)
            for o,a,b in ins: step(r,f[o],a,b)
            st.append(r)
        return [bytes(s[i] for s in st) for i in range(n)]
    for p7 in itertools.permutations(names):
        f=dict(zip(ops,p7))
        try:
            if sorted(run(f,traces[:6]))!=sorted(e[:6] for e in exp): continue
            cols=run(f,traces)
        except IndexError: continue
        if sorted(cols)==sorted(exp): return f,[cols.index(e) for e in exp]
def reverse(f,perm,exported,program,n):
    r=[0]*n
    for s,i in enumerate(perm): r[i]=exported[s]
    for o,a,b in reversed(program): step(r,f[o],a,b,True)
    return bytes(r)
