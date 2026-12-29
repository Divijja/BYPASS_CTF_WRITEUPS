import numpy as np, collections
exec(open('i.py').read().split('cnt=collections.Counter()')[0])
def edges(t): return [t[0,4:20],t[4:20,0],t[23,4:20],t[4:20,23]]
def bgof(s): return np.bincount(np.concatenate([s[2],s[21],s[:,2],s[:,21]]),minlength=4).argmax()
def check(bits,var):
    if var=='a': return syn(bits[:15])==0 and sum(bits)%2==0
    if var=='b':
        x=0
        for i,b in enumerate(bits):
            if b:x^=i
        return x==0 and sum(bits)%2==0
for var in 'ab':
    hist=collections.Counter(); tot=collections.Counter()
    for s in stones:
        r=[]
        for k in range(8):
            t=orient(s,k)
            if D(s,k)[22,1]!=bgof(s): continue
            r.append(sum(check([int(v)&1 for v in e],var) for e in edges(t)))
        r.sort(); hist[tuple(r)]+=1
    print(var,hist)
# raw sample
s=stones[1]
for k in range(8):
    if D(s,k)[22,1]==bgof(s):
        print(k,[''.join(str(int(v)&1) for v in e) for e in edges(orient(s,k))])
