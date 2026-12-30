from lib import *
import itertools
x=load(11)['data'];res=[];tot=0
for i in range(len(x['probes'][0][1])):
    s=sorted((sum((v[a] if v[c] else v[b])!=o[i] for v,o in x['probes']),[a,b,c]) for a,b,c in itertools.permutations(range(10),3))
    tot+=s[0][0];res.append(s[0][1])
    if s[0][0]==s[1][0]:print('tie',i,s[:3])
print(tot);submit(11,res)
