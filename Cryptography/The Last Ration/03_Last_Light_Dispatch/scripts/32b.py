import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(32);a1=carrier(A);e=B['observations'][0]['json']
q={x:a for x,a,b in e['probes']};r={x:b for x,a,b in e['probes']};qi={v:k for k,v in q.items()};p={y:r[qi[y]] for y in q};pi={v:k for k,v in p.items()}
a2=','.join(str(pi[t]) for t in e['target']);print(a1,a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256']);fin(32,a1,a2)
