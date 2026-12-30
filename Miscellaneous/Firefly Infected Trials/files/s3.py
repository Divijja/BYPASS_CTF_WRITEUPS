from lib import *
import itertools
x=load(3)['data'];fx=dict(x['fixed']);sols=[]
ops=['AND','OR','XOR','XNOR']
for c in itertools.product(*[[fx[i]] if i in fx else ops for i in range(7)]):
    for inp,out in x['probes']:
        w=list(inp)
        for (a,b),o in zip(x['edges'],c): w.append(F[o](w[a],w[b]))
        if [w[t] for t in x['taps']]!=out: break
    else: sols.append(list(c))
print(len(sols),sols[:5])
for s in sols:
    if dec(2,s): submit(3,s);break
else: print('no')
