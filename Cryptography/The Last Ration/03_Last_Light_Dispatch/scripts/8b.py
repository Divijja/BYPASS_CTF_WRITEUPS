import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(8);e=A['observations'][0]['json'];P={}
for d in sorted({c['device'] for c in e['calibration']}):
    C=[(c['reference'],c['raw']) for c in e['calibration'] if c['device']==d];best=None
    for g in e['gain_options']:
        for per in range(e['step_period_bounds'][0],e['step_period_bounds'][1]+1):
            k=Counter(r-g*t-t//per for t,r in C).most_common(2)
            if best is None or k[0][1]>best[0]:best=(k[0][1],g,k[0][0],per)
    print(d,best,len(C));P[d]=best[1:]
def inv(d,r):
    g,b,per=P[d];s=[t for t in range((r-b)//(g+1)-50,(r-b)//g+50) if g*t+b+t//per==r];assert len(s)==1,s;return s[0]
ev=sorted((inv(x['device'],x['raw']),x['id']) for x in e['events'])
a1=','.join(i for _,i in ev)+'|'+';'.join(f'{d}:{g},{b},{p}' for d,(g,b,p) in sorted(P.items()))
a2=mural(B['observations']);print(a1);fin(8,a1,a2)
