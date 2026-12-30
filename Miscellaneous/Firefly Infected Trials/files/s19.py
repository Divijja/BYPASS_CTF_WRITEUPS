from lib import *
x=load(19)['data'];c=x['costs'];G=[sum(1<<i for i in g) for g in x['groups']]
submit(19,list(min([sum(c[i] for i in range(len(c)) if m>>i&1),m] for m in range(1<<len(c)) if all(m&g for g in G))))
