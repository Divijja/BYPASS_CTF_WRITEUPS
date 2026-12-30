from lib import *
x=load(32)['data']
def cost(m):return sum(w*((sum(m>>i&1 for i in g)>=t)!=o) for g,t,w,o in zip(x['groups'],x['thresholds'],x['weights'],x['observed']))
submit(32,list(min((cost(m),m) for m in range(512))))
