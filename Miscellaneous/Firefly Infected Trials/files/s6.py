from lib import *
t=load(6)['data']['truth']
res=[]
for k in range(9):
    s=2**(9-k)
    res.append(len({t[i:i+s] for i in range(0,512,s) if t[i:i+s//2]!=t[i+s//2:i+s]}))
print(res);submit(6,res)
