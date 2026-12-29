import sys;sys.path.insert(0,'.')
from lib import *
P=load(25)
K=P[0][2]['known-experiments.json'];par=lambda v:bin(v).count('1')&1
masks=[];pol=[]
X=[];
for e in K['training']:
    h=0
    for i,c in enumerate(e['input']):
        x=(h<<1)|int(c);h=x&15;X.append((x,[int(v) for v in e['output'][3*i:3*i+3]]))
for ch in range(3):
    err,m,p=min((sum(par(x&m)^p!=o[ch] for x,o in X),m,p) for m in range(1,32) for p in(0,1));masks.append(m);pol.append(p)
C=P[0][2]['capture.json'];y=[int(v) for v in C['encoded']];N=len(y)//3
S={0:(0,'')}
for i in range(N):
    T={}
    for h,(c,s) in S.items():
        for b in(0,1):
            x=(h<<1)|b;cost=c+sum(par(x&masks[k])^pol[k]!=y[3*i+k] for k in range(3))
            t=(cost,s+str(b))
            if x&15 not in T or t<T[x&15]: T[x&15]=t
    S=T
bits=S[0][1][:-4];data=bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8))
assert zlib.crc32(data[:-4])==struct.unpack('>I',data[-4:])[0]
a1=data[:-4].decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pol))
d=P[1][2]['sensor.json'];I=d['impulses'];n=len(I)
I=[int(v) for v in I];xf=int(d['final_position']);R=d['readings'];cc=int(d['corrupt_count']);res=[]
rg=lambda k:range(int(d[k][0]),int(d[k][1])+1)
for D in rg('divisors'):
    for vf in rg('final_velocity_bounds'):
        x,v=xf,vf;xs=[x]
        for t in range(n-1,-1,-1):
            x=x-v;v=v-I[t]+x//D;xs.append(x)
        if x not in rg('initial_x_bounds') or v not in rg('initial_v_bounds'): continue
        xs.reverse()
        for k in rg('clock_shifts'):
            for g in d['gain_options']:
                if not all(0<=r['tick']+k+1<=n for r in R): continue
                b,c=collections.Counter(r['sensor']-g*xs[r['tick']+k+1] for r in R).most_common(1)[0]
                if c==len(R)-cc and b in rg('bias_bounds'):
                    bad=sorted(r['tick'] for r in R if r['sensor']!=g*xs[r['tick']+k+1]+b)
                    res.append('%d,%d,%d,%d,%d,%d,%d|'%(xs[0],v,D,vf,k,g,b)+','.join(map(str,bad)))
assert len(res)==1,res
print(a1,res);open('a25.txt','w').write(a1+'\n'+res[0])
