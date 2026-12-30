from lib import *
M=load(26)['data']['monomial_masks']
f=[sum((x&m)==m for m in M)&1 for x in range(1024)]
submit(26,[sum(f[x]!=f[x^(1<<i)] for x in range(1024)) for i in range(10)])
