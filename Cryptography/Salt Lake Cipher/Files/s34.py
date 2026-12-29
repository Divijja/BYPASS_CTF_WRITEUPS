from h import *; from lib import *
o=get(34)['observations'];p=o['p'];h_=o['h'];n=len(h_)
submit(34,solve([[h_[(i-j)%n] for j in range(n)] for i in range(n)],o['y'],p))
