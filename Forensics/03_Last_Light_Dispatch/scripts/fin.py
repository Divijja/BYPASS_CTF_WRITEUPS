import json
from el import unlock,show
def fin(n,a1,a2):
    json.dump([a1,a2],open(f'./a{n}.json','w'))
    ok=unlock(n+1,[a1,a2]) is not None;print('UNLOCK',n+1,ok)
    if ok:show(n+1)
