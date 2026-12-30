from lib import *
x=load(23)['data'];n=len(x['inputs'])
def run(flip=None):
    w=[]
    for i,v in enumerate(x['inputs']):w.append(v^(i==flip))
    for k,((a,b),o) in enumerate(zip(x['edges'],x['operations'])):w.append(F[o](w[a],w[b])^(n+k==flip))
    return w
N=run();res=[sum(1<<i for i,(a,b) in enumerate(zip(N,run(f))) if a!=b) for f in range(len(N))]
submit(23,res)
