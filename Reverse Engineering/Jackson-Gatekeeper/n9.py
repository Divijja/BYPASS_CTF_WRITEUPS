from lib import *
E=load(9,open('a8').read())['observations.json'];M={(s,o):(i,n) for s,i,o,n in E['probes']}
s=0;w=''
for o in E['target']: i,s=M[s,o];w+=str(i)
print(w,hashlib.sha256(w.encode()).hexdigest()==E['answer_sha256']);open('a9','w').write(w);show(10,w)
