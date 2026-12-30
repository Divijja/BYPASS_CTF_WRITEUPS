from lib import *
x=load(28)['data'];N=x['nodes']
submit(28,[bin(N[a]^N[b]).count('1') for a,b in x['edges']])
