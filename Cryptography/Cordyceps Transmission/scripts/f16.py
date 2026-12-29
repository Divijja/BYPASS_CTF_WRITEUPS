from lib import *
import collections,itertools
c=load(16);p=257
G=collections.defaultdict(list)
for o in c[0]['observations']:
    if not o['name'].startswith('shards'):continue
    raw=base64.b64decode(o['base64']);G[raw[:10]].append((raw[10],struct.unpack('>20H',raw[11:]),o['name'].split('/')[-1].split('.')[0]))
def interp(pts):
    k=8;A=[[pow(a,j,p) for j in range(k)]+list(v) for a,v in pts]
    for col in range(k):
        r=next(i for i in range(col,k) if A[i][col]);A[col],A[r]=A[r],A[col];inv=pow(A[col][col],-1,p);A[col]=[t*inv%p for t in A[col]]
        for i in range(k):
            if i!=col and A[i][col]:
                f=A[i][col];A[i]=[(a-f*b)%p for a,b in zip(A[i],A[col])]
    return [A[i][k:] for i in range(k)]
def ev(C,x):return tuple(sum(C[j][col]*pow(x,j,p) for j in range(8))%p for col in range(20))
chunks={};bad=[]
for tag,S in G.items():
    for sub in itertools.combinations(S,8):
        C=interp([(x,v) for x,v,_ in sub])
        b=[i for x,v,i in S if ev(C,x)!=v]
        if len(b)==2:break
    data=bytes(C[j][col] for j in range(8) for col in range(20))
    idx,L=data[0],data[1];body=data[:2+L]
    assert zlib.crc32(body)==int.from_bytes(data[2+L:6+L],'big')
    chunks[idx]=body[2:].decode();bad+=b
a=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad));print(len(G),sorted(chunks),a)
nxt(16,a,None) if False else None
open('a16.txt','w').write(a)
for o in c:print(o['record'])
p_=dec(17,a.encode()) if len(c)==1 else None
if len(c)==2:
    print(c[1]['specification'])
    for o in c[1]['observations'][:4]:print(o['name'],json.dumps(o.get('json',o.get('base64')))[:900])
    print(len(c[1]['observations']))
