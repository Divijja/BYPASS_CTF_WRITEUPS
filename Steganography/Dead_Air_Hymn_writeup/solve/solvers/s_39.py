import ast,zlib
from gf import solve_mod
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def circ(j):
    d=j['observations'][0]['json'];p=int(d['p']);A=[];b=[]
    for x,y in L(d['probes']):
        n=len(x)
        for i in range(n): A.append([y[(i-k)%n] for k in range(n)]);b.append(x[i])
    h=solve_mod(A,b,p);assert h
    out=[]
    for y in L(d['target']):
        n=len(y);out+=[sum(h[k]*y[(i-k)%n] for k in range(n))%p for i in range(n)]
    while out and out[-1]==0: out.pop()
    return ''.join(map(chr,out))
def trellis(j):
    o={x['name']:x['json'] for x in j['observations']};c=o['capture.json'];k=o['known-experiments.json'];tr=L(k['training'])
    par=lambda v:bin(v).count('1')&1;n=3
    xs=[];ys=[]
    for t in tr:
        h=0
        for i,ch in enumerate(t['input']):
            x=h<<1|int(ch);xs.append(x);ys.append(t['output'][n*i:n*i+n]);h=x&15
    masks=[];pol=[]
    for q in range(n):
        s,m,pl=max((sum((par(x&m)^pl)==int(y[q]) for x,y in zip(xs,ys)),m,pl) for m in range(1,32) for pl in (0,1))
        masks.append(m);pol.append(pl)
    enc=c['encoded'];cost={0:(0,'')}
    for i in range(0,len(enc),n):
        new={}
        for h,(cc,path) in cost.items():
            for b in (0,1):
                x=h<<1|b;e=cc+sum((par(x&masks[q])^pol[q])!=int(enc[i+q]) for q in range(n));s=x&15
                if s not in new or e<new[s][0]: new[s]=(e,path+str(b))
        cost=new
    bits=cost[0][1][:-int(c['tail_bits'])];by=int(bits,2).to_bytes(len(bits)//8,'big')
    msg=by[:-4];assert zlib.crc32(msg)==int.from_bytes(by[-4:],'big')
    return f"{msg.decode()}|{','.join(map(str,masks))}|{''.join(map(str,pol))}"
SOLVERS={'Circular Multiplication':circ,'Trellis Echo':trellis}
