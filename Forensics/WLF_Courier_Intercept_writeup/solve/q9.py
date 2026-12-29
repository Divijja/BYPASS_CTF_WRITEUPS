exec(open('chain.py').read())
import functools
sys.setrecursionlimit(10000)
d=json.loads(open('page9.json').read())['evidence'][0]['json']
a,b,S,D,I=d['first'],d['second'],d['substitution'],d['deletion'],d['insertion']
@functools.lru_cache(None)
def f(i,j):
    o=[]
    if i<len(a): o.append((D[a[i]]+f(i+1,j)[0],'D'))
    if j<len(b): o.append((I[b[j]]+f(i,j+1)[0],'I'))
    if i<len(a) and j<len(b): o.append((S[a[i]][b[j]]+f(i+1,j+1)[0],'M'))
    return min(o) if o else (0,'')
i=j=0;ops=''
while i<len(a) or j<len(b):
    c=f(i,j)[1];ops+=c;i+=c!='I';j+=c!='D'
ans='%d|%s'%(f(0,0)[0],ops)
open('ans9.txt','w').write(ans);print(ans);r=page(10,ans);print(r[:7000],len(r))
