import sys;sys.path.insert(0,'.')
from el import *
from la import *
from collections import Counter,defaultdict
A,B=load(5);e=A['observations'][0]['json'];p=e['p'];D={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
P=[(D[a,b],y) for a,b,y in e['shares'] if (a,b) in D];print(len(P))
k,E=12,9
M=[[pow(x,i,p) for i in range(k+E)]+[-y*pow(x,i,p) for i in range(E)] for x,y in P]
s,N=solve(M,[y*pow(x,E,p) for x,y in P],p);q,r=divmodp(s[:k+E],s[k+E:]+[1],p);a1=','.join(map(str,q));print(r,a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
T=B['observations'][0]['json'];R=B['observations'][1]['json'];S,I=T['states'],T['input_symbols'];tr=T['traces']
print(B['specification']);print(Counter(len(t['inputs']) for t in tr))
o={}
for t in tr:
    assert o.setdefault((t['start'],t['inputs'][0]),t['outputs'][0])==t['outputs'][0]
print(len(o));nx={}
v=defaultdict(Counter)
for t in tr:
    if len(t['inputs'])==1:v[t['start'],t['inputs'][0]][t['end']]+=100
    else:
        for q in S:
            if o[q,t['inputs'][1]]==t['outputs'][1]:v[t['start'],t['inputs'][0]][q]+=1
m=9
for x in o:
    c=v[x].most_common(3);nx[x]=c[0][0]
    if len(c)>1 and c[0][1]<2*c[1][1]:print(x,c)
C=Counter()
for t in tr:
    q=t['start'];bad=[]
    for j,(i,w) in enumerate(zip(t['inputs'],t['outputs'])):
        if o[q,i]!=w:bad.append(j)
        q=nx[q,i]
    C[tuple(bad),q==t['end']]+=1
print(C)
def run(s):
    q=R['initial'];m=''
    for w in R['encoded']:
        c=[i for i in I if o[q,i]==w];
        if not c:return
        m+=c[0];q=nx[q,c[0]]
    return m,q
m,q=run(0);print(q==R['terminal'],zlib.crc32(m.encode())==R['crc32'])
tb='\n'.join(f'{s},{i},{o[s,i]},{nx[s,i]}' for s in S for i in I)
a2=m+'|'+hashlib.sha256(tb.encode()).hexdigest()
json.dump([a1,a2],open('a5.json','w'));print(unlock(6,[a1,a2]) is not None);show(6)
