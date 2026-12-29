from h import *; from lib import *
o=get(36)['observations'];p=o['p'];S=o['states'];n=5
M=[solve(S[:-1],[s[i] for s in S[1:]],p) for i in range(n)];assert all(M)
try: submit(36,[x for r in M for x in r])
except AssertionError: submit(36,M)
