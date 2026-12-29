import sys,json,zlib,struct,itertools;sys.path.append('.');import L,lib
from fractions import Fraction as Fr
from collections import defaultdict
P=L.load(19);j=json.loads(P[0][1]['press.json']);A=j['alphabet'];w=j['weights'];tot=sum(w);x=Fr(int(j['tag_hex'],16),2**int(j['denominator_power']));o=''
cum=[0]
for v in w:cum.append(cum[-1]+v)
for _ in range(int(j['length'])):
    y=x*tot;k=next(i for i in range(len(w)) if cum[i]<=y<cum[i+1]);o+=A[k];x=(y-cum[k])/w[k]
assert zlib.crc32(o.encode())==int(j['crc32'])
F=P[1][1];G=defaultdict(list)
for n,b in F.items():
    if n.startswith('shards/'):G[b[:10]].append((b[10],struct.unpack('>20H',b[11:]),n[7:-4]))
chunks={};bad=[];cols_cache={}
def inv_matrix(xs):
    cols=[lib.solve_mod([[pow(a,k,257) for k in range(8)]+[int(i==t)] for i,a in enumerate(xs)],8,257) for t in range(8)]
    return cols
for tag,sh in G.items():
    n=len(sh);print(n,end=' ',flush=True)
    for sub in itertools.combinations(range(n),8):
        M=inv_matrix([sh[i][0] for i in sub])
        co=[[sum(M[t][d]*sh[i][1][c] for t,i in enumerate(sub))%257 for c in range(20)] for d in range(8)]
        if any(v>255 for r in co for v in r):continue
        wrong=[s for s in sh if any(sum(co[d][c]*pow(s[0],d,257) for d in range(8))%257!=s[1][c] for c in range(20))]
        if len(wrong)==2:break
    else:raise Exception('nofit')
    data=bytes(v for r in co for v in r);idx,ln=data[0],data[1]
    assert zlib.crc32(data[:2+ln])==int.from_bytes(data[2+ln:6+ln],'big');chunks[idx]=data[2:2+ln].decode();bad+=[s[2] for s in wrong]
assert sorted(chunks)==list(range(len(chunks)))
L.save(19,o+'\n'+''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad)))
