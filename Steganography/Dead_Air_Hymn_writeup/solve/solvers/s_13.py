import ast
from collections import Counter
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def align(j):
    d=j['observations'][0]['json'];a=L(d['first']);b=L(d['second']);S=L(d['substitution']);D=L(d['deletion']);I=L(d['insertion'])
    n,m=len(a),len(b);F=[[0]*(m+1) for _ in range(n+1)];C=[['']*(m+1) for _ in range(n+1)]
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            o=[]
            if i<n: o.append((D[a[i]]+F[i+1][k],'D',i+1,k))
            if k<m: o.append((I[b[k]]+F[i][k+1],'I',i,k+1))
            if i<n and k<m: o.append((S[a[i]][b[k]]+F[i+1][k+1],'M',i+1,k+1))
            if o:
                c,op,x,y=min(o);F[i][k]=c;C[i][k]=op
    i=k=0;s=''
    while i<n or k<m:
        op=C[i][k];s+=op;i+=op in 'DM';k+=op in 'IM'
    return f'{F[0][0]}|{s}'
def volume(j):
    d=j['observations'][0]['json'];pr=L(d['probes']);src=[]
    for o in range(7):
        best=max((Counter(x[i]^y[o] for x,y in pr).most_common(1)[0][::-1]+(i,) for i in range(7)))
        n,mask,i=best;assert n>=len(pr)-5;src.append((i,mask))
    assert len({i for i,_ in src})==7
    out=bytearray()
    for row in L(d['target']):
        w=[None]*7
        for o,(i,m) in enumerate(src):
            if row[o] is not None: w[i]=row[o]^m
        h=w.index(None);x=0
        for v in w:
            if v is not None: x^=v
        w[h]=x;out+=bytes(w[:6])
    return out.decode()
SOLVERS={'Sequence Alignment':align,'Masked Parity Volume':volume}
