from lib import *
x=load(31)['data'];T=x['transition'];v=[1]+[0]*(len(T)-1);res=[]
for _ in range(45):
    n=[0]*len(T)
    for i,c in enumerate(v):
        for j in T[i]:n[j]=(n[j]+c)%1000000007
    v=n;res.append(sum(v[a] for a in x['accepting'])%1000000007)
submit(31,res)
