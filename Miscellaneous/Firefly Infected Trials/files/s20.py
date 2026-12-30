from lib import *
x=load(20)['data'];w=x['weights'];n=len(w)
b=max((sum(w[i] for i in range(n) if m>>i&1),-m) for m in range(1<<n) if not any(m>>a&1 and m>>c&1 for a,c in x['pairs']))
submit(20,[b[0],-b[1]])
