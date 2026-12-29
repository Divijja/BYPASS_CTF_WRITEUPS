from lib import *
from functools import lru_cache
E=load(19,open('a18').read())['parse.json'];T=E['terminals'];R=E['rules'];LC=E['leaf_costs']
for name,leaf in (('value',lambda i:str(T[i])),('pos',lambda i:str(i)),('sym',lambda i:E['symbols'][T[i]]),('zero',lambda i:'0')):
    @lru_cache(None)
    def best(N,i,j):
        if j-i==1: return (LC[N][T[i]],f'{N}({leaf(i)})')
        o=[]
        for p,l,r,c in R:
            if p==N:
                for k in range(i+1,j):
                    a=best(l,i,k);b=best(r,k,j)
                    if a and b:o.append((c+a[0]+b[0],f'{N}({a[1]},{b[1]})'))
        return min(o) if o else None
    c,t=best(E['root'],0,len(T));ans=f'{c}|{t}'
    try: note(20,ans)
    except Exception: print(name,'no');continue
    print(name,ans);open('a19','w').write(ans);show(20,ans);break
