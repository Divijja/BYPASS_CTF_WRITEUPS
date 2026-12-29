from h import *; from lib import *
o=get(31)['observations'];p=o['p'];M=o['rows']
X=solve(M,o['right'],p);print(X,len(null(M,9,p)));submit(31,X)
