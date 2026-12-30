import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(30);e=A['observations'][0]['json'];T={(s,o):(i,n) for s,i,o,n in e['probes']};q=0;out=''
for o in e['target']:i,q=T[q,o];out+=str(i)
print(out,hashlib.sha256(out.encode()).hexdigest()==e['answer_sha256']);fin(30,out,vault(B))
