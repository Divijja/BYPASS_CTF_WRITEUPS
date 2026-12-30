import json,itertools
exec(open('chain.py').read())
j=json.load(open('note16.json'))['evidence'][0]['json']
W=j['weights']
def side(ids):
    for k in range(len(ids)+1):
        for c in itertools.combinations(ids,k): yield k,sum(W[i] for i in c),sum((i+1)**3 for i in c),c
A={}
for k,s,t,c in side(range(17)):A[(k,s,t)]=c
for k,s,t,c in side(range(17,34)):
    q=(15-k,j['sum']-s,j['check']-t)
    if q in A:
        a=','.join(map(str,A[q]+c));print(a,hashlib.sha256(a.encode()).hexdigest()==j['answer_sha256'])
        json.dump(a,open('a16.json','w'));unlock(17,a);break
