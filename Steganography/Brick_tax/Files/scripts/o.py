import numpy as np, collections
exec(open('m.py').read().split("Dist=np.array")[0])
uni=collections.defaultdict(list); zc=collections.Counter()
for n in range(100):
    for e in range(4):
        c=np.where(S[n][1][e]<=2)[0]
        if len(c)==1: uni[int(c[0])].append((n,'NWSE'[e],int(S[n][1][e][c[0]])))
    z=''.join('NWSE'[e] for e in range(4) if S[n][1][e][0]<=2)
    zc[z]+=1
print(zc)
print(len(uni), collections.Counter(len(v) for k,v in uni.items() if k))
bad=[(k,v) for k,v in uni.items() if k and (len(v)>2 or (len(v)==2 and ''.join(sorted(v[0][1]+v[1][1])) not in ('NS','EW')))]
print(len(bad), bad[:12])
good=[(k,v) for k,v in uni.items() if k and len(v)==2 and ''.join(sorted(v[0][1]+v[1][1])) in ('NS','EW')]
print(len(good), good[:8])
