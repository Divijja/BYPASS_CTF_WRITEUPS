from lib import *
import itertools
e=json.load(open('n10.txt'))['evidence'][0]['json'];w=e['weights'];n=len(w);bad={tuple(x) for x in e['incompatibilities']}
def rec(rem,k):
    if not rem: return ()
    if k==0 or sum(w[i] for i in rem)>k*e['capacity']: return None
    f,rest=rem[0],rem[1:];C=[]
    for r in range(len(rest)+1):
        for c in itertools.combinations(rest,r):
            s=(f,)+c
            if sum(w[i] for i in s)<=e['capacity'] and not any(p in bad for p in itertools.combinations(s,2)):C.append(s)
        if r>5:break
    for s in sorted(C):
        x=rec(tuple(i for i in rem if i not in s),k-1)
        if x is not None:return (s,)+x
for k in range(1,16):
    x=rec(tuple(range(n)),k)
    if x: break
a=f'{len(x)}|'+';'.join(','.join(map(str,s)) for s in x);print(a);t=unlock(11,a)
if t: open('a10','w').write(a);show(t,16000)
