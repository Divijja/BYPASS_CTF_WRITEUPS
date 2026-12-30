from lib import *
import math
x=load(15)['data'];w=x['true_weights'];cnt=tot=0
for m in range(1<<14):
    v=[(m>>i)&1 for i in range(14)]
    if all(any(v[abs(l)-1]==(l>0) for l in c) for c in x['clauses']):
        cnt+=1;tot+=math.prod(w[i] for i in range(14) if v[i])
submit(15,[cnt,tot])
