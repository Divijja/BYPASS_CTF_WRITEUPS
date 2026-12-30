from lib import *
q=load(22)['data']['sequence']
i0=sum(b<<i for i,b in enumerate(q[:9]))
for m in range(512):
    s=i0;o=[]
    for _ in q:
        o.append(s&1);s=(s>>1)|((bin(s&m).count('1')&1)<<8)
    if o==q:
        if dec(21,[i0,m,s]):submit(22,[i0,m,s]);break
else:print('no')
