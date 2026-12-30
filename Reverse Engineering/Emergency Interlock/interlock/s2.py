import heapq,sys
exec(open('nx.py').read())
tok='8a86e5f0e8dbc68f67321a9c75e0a7d636cbba9e551f7ba983b4bedbac2432f2e079937f7bf5bc6a5446e27e2cd2c9b243fa22a819703a5b2b3ac7739504d7552f9927711cbebc9e7acd6c032737199ee082a07f9d525275b068'
d=json.loads(dec(2,open('a1.txt').read()))
e=d['evidence'][0]['json'];g=e['rows'];L=e['time_limit']
keys={};doors={}
for r,row in enumerate(g):
    for c,ch in enumerate(row):
        if ch in 'abc':keys[(r,c)]=(len(keys),ch)
        if ch in 'ABC':doors[(r,c)]=(len(doors),ch)
        if ch=='S':S=(r,c)
nk={l:[i for i,x in keys.values() if x==l] for l in 'abc'};nd={l:[i for i,x in doors.values() if x==l.upper()] for l in 'abc'}
full=lambda K,D,sw: K==(1<<len(keys))-1 and D==(1<<len(doors))-1 and sw==15
pq=[(0,'',S,0,0,0)];seen=set()
while pq:
    t,p,pos,K,D,sw=heapq.heappop(pq)
    if (t,pos,K,D,sw) in seen: continue
    seen.add((t,pos,K,D,sw))
    if g[pos[0]][pos[1]]=='X': submit(3,f'{t}|{p}');break
    for m,(dr,dc) in zip('DLRUW',[(1,0),(0,-1),(0,1),(-1,0),(0,0)]):
        r,c=pos[0]+dr,pos[1]+dc
        if not(0<=r<len(g) and 0<=c<len(g[r])):continue
        ch=g[r][c];K2,D2,s2=K,D,sw
        nt=t+(1 if m=='W' or ch!='~' else 3)
        if nt>L:continue
        if m!='W':
            if ch=='#':continue
            if ch in 'abc':K2|=1<<keys[(r,c)][0]
            if ch in 'ABC':
                i=doors[(r,c)][0]
                if not D>>i&1:
                    l=ch.lower()
                    if sum(K>>j&1 for j in nk[l])-sum(D>>j&1 for j in nd[l])<1:continue
                    D2|=1<<i
            if ch in '1234':s2^=1<<(int(ch)-1)
            if ch=='!' and sw!=15:continue
            if ch=='%' and sw&5!=5:continue
            if ch=='?' and nt%5 not in(0,1):continue
            if ch=='X' and not full(K2,D2,s2):continue
        heapq.heappush(pq,(nt,p+m,(r,c),K2,D2,s2))
