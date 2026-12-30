import json
exec(open('chain.py').read())
j=json.load(open('note15.json'))['evidence'][0]['json']
C=j.get('costs',j.get('assignment_costs'));n=len(C)
prev_=[[] for _ in range(n)]
for a,b in j['edges']:prev_[max(a,b)].append(min(a,b))
suf=[0]*(n+1)
for i in range(n-1,-1,-1):suf[i]=suf[i+1]+min(C[i])
best=[10**9,None];x=[0]*n
def go(i,c):
    if c+suf[i]>=best[0]:return
    if i==n:best[0],best[1]=c,x[:];return
    for k in range(4):
        if all(x[p]!=k for p in prev_[i]):x[i]=k;go(i+1,c+C[i][k])
go(0,0)
a='%d|'%best[0]+''.join(map(str,best[1]));print(a)
json.dump(a,open('a15.json','w'))
unlock(16,a)
