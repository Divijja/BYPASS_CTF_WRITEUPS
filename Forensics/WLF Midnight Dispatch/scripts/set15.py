from common import *
import numpy as np
R=load(15);J=obs(R[0],'binary-calibration.json');print([(k,str(v)[:80]) for k,v in J.items() if k!='traces'])
N=1<<20;T=J['traces'];rows=[]
for j in range(20):
    a=np.zeros(N,np.int32)
    for x,y in T: a[x]+=1-2*((y>>j)&1)
    h=1
    while h<N:
        a=a.reshape(-1,2*h);u=a[:,:h].copy();v=a[:,h:];a[:,:h]=u+v;a[:,h:]=u-v;a=a.reshape(-1);h*=2
    i=int(np.abs(a).argmax());rows.append((i,int(a[i]<0),(len(T)-abs(int(a[i])))//2,len(T)))
print(rows[:4])
main=next(v for k,v in J.items() if k not in('width','traces','answer_sha256'))
def inv(y):
    M=[[m,((y>>j)&1)^c] for j,(m,c,*_) in enumerate(rows)]
    for b in range(20):
        i=next(i for i in range(b,20) if M[i][0]>>b&1);M[b],M[i]=M[i],M[b]
        for k in range(20):
            if k!=b and M[k][0]>>b&1: M[k][0]^=M[b][0];M[k][1]^=M[b][1]
    return sum(M[b][1]<<b for b in range(20))
a1=','.join(f'{inv(y):05x}' for y in main);print(a1[:80])
C=obs(R[1],'rack-card.json');p=C['field'];G=collections.defaultdict(list)
for o in R[1]['observations']:
    if 'base64' in o:
        b=base64.b64decode(o['base64']);G[b[:10]].append((o['name'].split('/')[-1][:-4],b[10],struct.unpack('>20H',b[11:])))
def solve(M,n):
    for c in range(n):
        i=next(i for i in range(c,n) if M[i][c]);M[c],M[i]=M[i],M[c];iv=pow(M[c][c],-1,p);M[c]=[v*iv%p for v in M[c]]
        for j in range(n):
            if j!=c: f=M[j][c];M[j]=[(u-f*v)%p for u,v in zip(M[j],M[c])]
    return M
chunks={};bad=[]
for tag,sh in G.items():
    found=None
    for ex in itertools.combinations(range(len(sh)),2):
        g=[s for i,s in enumerate(sh) if i not in ex]
        M=solve([[pow(x,k,p) for k in range(8)]+list(v) for _,x,v in g[:8]],8)
        co=[[M[k][8+c] for k in range(8)] for c in range(20)]
        if all(sum(co[c][k]*pow(x,k,p) for k in range(8))%p==v[c] for _,x,v in g for c in range(20)): found=(co,ex);break
    co,ex=found;bad+=[sh[i][0] for i in ex]
    data=bytes(co[c][k] for k in range(8) for c in range(20))
    idx,L=data[0],data[1];body=data[:2+L];assert zlib.crc32(body)==int.from_bytes(data[2+L:6+L],'big');chunks[idx]=data[2:2+L]
a2=b''.join(chunks[i] for i in sorted(chunks)).decode()+'|'+','.join(sorted(bad));print(len(chunks),a2[-80:])
advance(15,[a1,a2])
