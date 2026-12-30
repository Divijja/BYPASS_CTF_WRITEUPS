from lib import *
e=json.load(open('n14.txt'))['evidence'][0]['json'];I=e['items'];B=e['budgets'];n=len(I)
suf=[sum(x['value'] for x in I[i:]) for i in range(n+1)];best=(1,())
def r(i,b,v,s):
    global best
    if -v-suf[i]>best[0]:return
    if i==n: best=min(best,(-v,s));return
    c=I[i]['costs']
    if all(x<=y for x,y in zip(c,b)): r(i+1,[y-x for x,y in zip(c,b)],v+I[i]['value'],s+(I[i]['id'],))
    r(i+1,b,v,s)
r(0,B,0,())
a=f'{-best[0]}|'+','.join(best[1]);print(a);t=unlock(15,a)
if t: open('a14','w').write(a);show(t,24000)
