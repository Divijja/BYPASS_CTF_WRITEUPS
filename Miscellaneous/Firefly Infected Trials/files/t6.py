from t0 import *
import itertools
y=data(6);w=y['weights'];C=y['capacity'];n=len(w)
bad={frozenset(p) for p in y['incompatibilities']}
def part(k):
    B=[]
    def go(i):
        if i==n:yield [b[:] for b in B];return
        for b in B:
            if sum(w[j] for j in b)+w[i]<=C and not any(frozenset((i,j)) in bad for j in b):
                b.append(i);yield from go(i+1);b.pop()
        if len(B)<k:
            B.append([i]);yield from go(i+1);B.pop()
    yield from go(0)
for k in range(1,n+1):
    s=min(part(k),default=None)
    if s:break
a=f"{k}|"+';'.join(','.join(map(str,b)) for b in s);print(a)
z=data(6,1);names=['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR']
ops=[35,75,92,99,116,153,221];M=65535
def run(r,prog,m,inv=False):
    r=list(r)
    for o,x,b in (prog[::-1] if inv else prog):
        k=m[o]
        if k=='XOR':r[x]^=b
        elif k=='ADD':r[x]=(r[x]+(-b if inv else b))&M
        elif k=='ROT':
            s=(-b if inv else b)%16;r[x]=((r[x]<<s)|(r[x]>>(16-s)))&M
        elif k=='SWAP':r[x],r[b]=r[b],r[x]
        elif k=='MIX':r[x]=(r[x]+(-r[b] if inv else r[b]))&M
        elif k=='MUL':
            u=2*b+1;r[x]=r[x]*(pow(u,-1,65536) if inv else u)&M
        else:r[x]^=r[b]&0xfff0
    return r
every=[i for p in z['probes'] for i in p[1]]+z['program']
S=[]
for p in itertools.permutations(names):
    m=dict(zip(ops,p))
    if any(m[o] in('SWAP','MIX','ANDXOR') and b>=12 for o,x,b in every):continue
    if all(run(i,pr,m)==o for i,pr,o in z['probes']):S.append(m)
print(len(S))
for m in S:
    b=','.join(map(str,run(z['terminal'],z['program'],m,True)))
    if hashlib.sha256(b.encode()).hexdigest()==z['answer_sha256']:answer(6,[a,b]);break
else:print('no')
