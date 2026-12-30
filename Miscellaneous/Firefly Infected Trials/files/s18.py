from lib import *
x=load(18)['data']
s=min((sum((bin(i&m).count('1')&1)^b!=y for i,y in x['rows']),[m,b]) for m in range(256) for b in (0,1))
print(s);submit(18,s[1])
