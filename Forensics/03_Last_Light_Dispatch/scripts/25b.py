import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(25);e=A['observations'][0]['json'];J=e['jobs'];nj=len(J);M=e['machines'];best=[10**9,None]
rem=[sum(d for _,d in j) for j in J]
def dfs(nx,jr,mr,seq,ms):
    if len(seq)==3*nj:
        if ms<best[0]:best[:]=[ms,seq[:]]
        return
    lb=max([ms]+[jr[j]+sum(d for _,d in J[j][nx[j]:]) for j in range(nj)])
    mrem=[0]*M
    for j in range(nj):
        for m,d in J[j][nx[j]:]:mrem[m]+=d
    lb=max([lb]+[mr[m]+mrem[m] for m in range(M)])
    if lb>=best[0]:return
    for j in range(nj):
        if nx[j]<3:
            m,d=J[j][nx[j]];s=max(jr[j],mr[m]);f=s+d
            o=(jr[j],mr[m]);jr[j]=f;mr[m]=f;nx[j]+=1;seq.append(j)
            dfs(nx,jr,mr,seq,max(ms,f))
            seq.pop();nx[j]-=1;jr[j],mr[m]=o
dfs([0]*nj,[0]*nj,[0]*M,[],0);a1=f'{best[0]}|'+','.join(map(str,best[1]))
e=B['observations'][0]['json'];G=defaultdict(list)
for sq,k,pv,st,cr in e['rows']:G[sq].append((k,pv,st,cr))
out=b''
for sq in sorted(G):
    rs=G[sq];k,pv,_,cr=rs[0];st=[Counter(r[2][i] for r in rs).most_common(1)[0][0] for i in range(8)]
    p=pv;o=bytearray()
    for s in st:x=s^p^k;o.append(x);p=x
    assert zlib.crc32(bytes(o))==cr;out+=o
print(a1,out,hashlib.sha256(out).hexdigest()==e['answer_sha256']);fin(25,a1,out.decode())
