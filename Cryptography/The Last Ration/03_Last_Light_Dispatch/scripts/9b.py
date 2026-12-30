import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(9);a1=qap(A['observations'][0]['json']);e=B['observations'][0]['json'];S={}
for st,rot,fr in e['records']:
    for opt in('a','b'):pass
def build(mode):
    S={}
    for st,rot,fr in e['records']:
        n=len(fr)
        if mode==0:un=fr[-rot:]+fr[:-rot] if rot else fr   # undo left rotation
        else:un=fr[rot:]+fr[:rot]
        for i,v in enumerate(un):
            k=(st+i)%101
            if S.setdefault(k,v)!=v:return None
    return S
for m in(0,1):
    S=build(m)
    if S and all(i in S for i in e['indices']):
        a2=','.join(str(S[i]) for i in e['indices']);print(m,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
        if hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256']:break
print(a1,a2);fin(9,a1,a2)
