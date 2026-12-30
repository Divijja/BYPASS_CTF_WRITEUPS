from lib import *
x=load(10)['data'];n=7
G={'MIN':min,'MAX':max,'ADD3':lambda a,b:(a+b)%3,'MUL3':lambda a,b:a*b%3,'SUB3':lambda a,b:(a-b)%3,'EQ':lambda a,b:int(a==b)}
res=[];tot=0
for i,(a,b) in enumerate(x['edges']):
    s=sorted((sum(f((inp+o)[a],(inp+o)[b])!=o[i] for inp,o in x['probes']),k) for k,f in G.items())
    tot+=s[0][0];res.append(s[0][1])
print(tot);submit(10,res)
