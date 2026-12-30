from lib import *
x=load(30)['data'];M=[m for m in range(8192) if all(any((m>>(abs(l)-1)&1)==(l>0) for l in c) for c in x['clauses'])]
a=o=None;a=8191;o=0
for m in M:a&=m;o|=m
submit(30,[a,8191&~o,len(M)])
