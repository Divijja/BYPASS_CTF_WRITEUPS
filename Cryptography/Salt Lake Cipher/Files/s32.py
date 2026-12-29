from h import *; from lib import *
o=get(32)['observations'];p=o['p'];R=o['rows']
F=bw(R,7,6,p);F=(F+[0]*8)[:8]
bad=sorted(i for i,(x,y) in enumerate(R) if peval(F,x,p)!=y);print(bad);submit(32,[F,bad])
