import sys;sys.path.insert(0,'.')
from el import *;from fin import fin;from lib import *
A,B=load(46);e=A['observations'][0]['json'];I=e['items'];cls=defaultdict(list)
for it in I:cls[it['class']].append(it)
ks=sorted(cls);print({k:len(v) for k,v in cls.items()})
def combos(group):
    res=[((0,0),())]
    for k in group:
        new=[]
        for c in itertools.combinations(cls[k],e['class_counts'][k-min(ks)] if min(ks)>0 else e['class_counts'][k]):
            sm=sum(x['mass'] for x in c);sf=sum(x['flux'] for x in c);ids=tuple(x['id'] for x in c)
            for (m,f),i in res:new.append(((m+sm,f+sf),i+ids))
        res=new
    return res
L=combos(ks[:2]);R=defaultdict(list)
for (m,f),i in combos(ks[2:]):R[(m,f)].append(i)
sol=[sorted(i+j) for (m,f),i in L for j in R.get((e['total_mass']-m,e['total_flux']-f),[])];print(len(sol))
fin(46,','.join(sol[0]),scans(B['observations'][0]['json']))
