from lib import *
x=load(29)['data'];s=x['initial'];seen={}
while s not in seen:
    seen[s]=len(seen)
    s=sum((bin(s&m).count('1')&1)<<i for i,m in enumerate(x['masks']))^x['bias']
submit(29,[s,seen[s],len(seen)-seen[s]])
