import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(33);a1=partition(A['observations'][0]['json']);e=B['observations'][0]['json'];p=e['p'];X=dict(e['lane_calibration'])
for si,li in((0,1),(1,0)):
    G=defaultdict(list)
    for pk in e['packets']:G[pk[si]].append((X[pk[li]],pk[2]))
    out=b'';ok=True
    for s in sorted(G):
        pts=G[s];c,N=solve([[pow(x,i,p) for i in range(6)] for x,y in pts],[y for x,y in pts],p)
        if c is None or N:ok=False;break
        out+=bytes(c)
    if ok:print(si,out,hashlib.sha256(out).hexdigest()==e['answer_sha256']);a2=out.decode()
fin(33,a1,a2)
