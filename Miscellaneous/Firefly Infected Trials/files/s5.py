from lib import *
x=load(5)['data'];n=x['input_count'] if isinstance(x['input_count'],int) else int(x['input_count'])
res=[]
for i,((a,b),op) in enumerate(zip(x['edges'],x['nominal'])):
    mm={k:sum(F[k]((inp+out)[a],(inp+out)[b])!=out[i] for inp,out in x['observations']) for k in F}
    s=sorted(mm,key=mm.get)
    if mm[s[0]]<mm[op]:print(i,op,[(k,mm[k]) for k in s[:3]],mm[op]);res.append([i,s[0]])
submit(5,res)
