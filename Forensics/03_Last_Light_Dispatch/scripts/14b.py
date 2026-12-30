import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(14);g={o['name']:o for o in A['observations']};fx=g['assembler-fixtures.json']['json']['fixtures'];pk=[]
for j in range(3):
    c=Counter((k,f['logical'][k]^bytes.fromhex(f['packed'])[j]) for f in fx for k in range(3)).most_common(2);print(c);pk.append(c[0][0])
def unpack(raw):
    o=[]
    for i in range(0,len(raw),3):
        l=[0]*3
        for j,(k,m) in enumerate(pk):l[k]=raw[i+j]^m
        o.append(l)
    return o
tr=g['compound-traces.json']['json'];R=tr['registers']
TB=[(list(bytes.fromhex(t['before'])),unpack(bytes.fromhex(t['packed_stream'])),list(bytes.fromhex(t['exported_after']))) for t in tr['traces']]
prog=unpack(base64.b64decode(g['program.bin']['base64']));term=bytes.fromhex(g['terminal.json']['json']['exported'])
h,perm,m,ops=vm(TB,R,prog,term)
a1=h+'|'+','.join(str(k) for k,_ in pk)+'|'+','.join(str(x) for _,x in pk)+'|'+','.join(map(str,perm))+'|'+','.join(f'{o}:{m[o]}' for o in ops)
e=B['observations'][0]['json'];p=e['p'];ex=[]
for b,c in e['calibration']:
    x=1;k=0
    while x!=c:x=x*b%p;k+=1
    ex.append(k)
m2=bytes(pow(t,pow(ex[j%8],-1,65536),p) for j,t in enumerate(e['target']));print(m2,hashlib.sha256(m2).hexdigest()==e['answer_sha256'])
print(a1);fin(14,a1,m2.decode())
