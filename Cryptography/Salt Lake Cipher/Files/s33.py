from h import *; from itertools import combinations
o=get(33)['observations'];p=o['p'];I=o['items']
c=[list(s) for s in combinations(range(len(I)),5) if [sum(pow(I[i],k,p) for i in s)%p for k in range(1,6)]==o['moments']]
print(c);submit(33,c[0])
