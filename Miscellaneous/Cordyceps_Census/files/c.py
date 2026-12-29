import csv,collections,json,hashlib,zlib,base64,sys
csv.field_size_limit(10**9)
r=list(csv.reader(open(sys.argv[1],encoding='utf-8')))
g=[[int(c) for c in x[2].zfill(9)] for x in r if x[0]=='grid']
def solve():
    best=None
    for i in range(9):
        for j in range(9):
            if not g[i][j]:
                o=set(g[i])|{g[a][j] for a in range(9)}|{g[a][b] for a in range(i//3*3,i//3*3+3) for b in range(j//3*3,j//3*3+3)}
                c=[d for d in range(1,10) if d not in o]
                if best is None or len(c)<len(best[2]): best=(i,j,c)
    if not best: return True
    i,j,c=best
    for d in c:
        g[i][j]=d
        if solve(): return True
    g[i][j]=0
    return False
assert solve()
gl=sorted((x for x in r if x[0]=='glyph'),key=lambda x:int(x[1]))
msg=''
for x in gl:
    a,b,s=json.loads(x[2]); msg+=s[g[a][b]-1]
print(repr(msg))
arc=collections.defaultdict(dict)
for x in r:
    if x[0]=='archive':
        s,p,t=map(int,x[1].split(':')); arc[s][p]=x[2]
print(len(arc))
data={s:base64.b64decode(''.join(d[i] for i in sorted(d))) for s,d in arc.items()}
def dec(s,prev):
    ks=hashlib.shake_256(b'CC'+s.to_bytes(4,'big')+prev.encode()).digest(len(data[s]))
    return zlib.decompress(bytes(a^b for a,b in zip(data[s],ks))).decode()
t=dec(1,msg); open(sys.argv[2],"w",newline="",encoding="utf-8").write(t)
