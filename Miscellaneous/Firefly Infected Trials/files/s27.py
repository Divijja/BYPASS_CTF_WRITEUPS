from lib import *
x=load(27)['data'];sim=[]
for inp,_ in x['observations']:
    w=list(inp)
    for (a,b),o in zip(x['edges'],x['ops']):w.append(F[o](w[a],w[b]))
    sim.append(w[5:])
res=[]
for j in range(len(x['observations'][0][1])):
    col=[o[j] for _,o in x['observations']]
    m=[i for i in range(len(x['ops'])) if [s[i] for s in sim]==col]
    res.append(m[0])
submit(27,res)
