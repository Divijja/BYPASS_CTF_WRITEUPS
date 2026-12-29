from lib import *
E=load(11,open('a10').read())['observations.json'];x=list(map(int,E['terminal']))
for i,j,c in reversed(E['operations']): x[i]-=c*x[j]**2
w=','.join(map(str,x));print(w,hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256']);open('a11','w').write(w);show(12,w)
