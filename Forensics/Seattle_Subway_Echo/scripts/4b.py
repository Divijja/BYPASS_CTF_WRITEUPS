import sys;sys.path.insert(0,'.')
from el import *
from la import *
import itertools,cmath
A,B=load(4);e=A['observations'][0]['json'];n=e['block_samples'];b=e['bin']
def ph(x):
    s=[sum(v*cmath.exp(-2j*cmath.pi*b*i/n) for i,v in enumerate(x[k:k+n])) for k in range(0,len(x),n)]
    return [round(cmath.phase(q/p)/(cmath.pi/2))%4 for p,q in zip(s,s[1:])]
print(list(zip(e['pilot_text'][1:],ph(e['pilot']))));d=ph(e['target']);a1=None
for pm in itertools.permutations(range(4)):
    m=bytes(sum(pm[d[i+j]]<<(6-2*j) for j in range(4)) for i in range(0,len(d)-3,4))
    if hashlib.sha256(m).hexdigest()==e['answer_sha256']:a1=m.decode();print(pm,a1)
e=B['observations'][0]['json'];K={int(k):v for k,v in e['known'].items()};N=169
M=[[1 if i==k else 0 for i in range(N)] for k in K];y=list(K.values())
for q in e['parities']:
    s=set(q['cells']);M.append([int(i in s) for i in range(N)]);y.append(q['parity'])
x,ns=solve(M,y,2);a2=''.join(map(str,x));print(len(ns),zlib.crc32(a2.encode())==e['checksum'])
json.dump([a1,a2],open('a4.json','w'));print(unlock(5,[a1,a2]) is not None);show(5)
