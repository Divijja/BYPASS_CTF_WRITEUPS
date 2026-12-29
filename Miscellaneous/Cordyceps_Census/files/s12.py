import sys;sys.path.insert(0,'.')
from lib import *
import heapq
from fractions import Fraction as Fr
P=load(12)
d=P[0][2]['observations.json'];C=collections.defaultdict(list)
for c,t,l in d['tie_points']: C[c].append((t,l))
Q={}
for c,pts in C.items():
    best=(0,None)
    for tri in itertools.combinations(pts,3):
        (x0,y0),(x1,y1),(x2,y2)=tri
        if len({x0,x1,x2})<3: continue
        a=(Fr(y2-y0,x2-x0)-Fr(y1-y0,x1-x0))/(x2-x1); b=Fr(y1-y0,x1-x0)-a*(x0+x1); k=y0-a*x0*x0-b*x0
        if a<=0 or a.denominator>1 or b.denominator>1 or k.denominator>1: continue
        a,b,k=int(a),int(b),int(k)
        n=sum(a*x*x+b*x+k==y for x,y in pts)
        if n>best[0]: best=(n,(a,b,k))
    Q[c]=best[1]; print(c,best,len(pts))
out=[]
for c,l in d['targets']:
    a,b,k=Q[c]; s=[x for x in range(100000) if a*x*x+b*x+k==l]; assert len(s)==1,(c,l,s); out.append(s[0])
a1=','.join(map(str,out));assert hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256']
d=P[1][2]['labyrinth.json'];R=d['rows']
S=next((r,c) for r,row in enumerate(R) for c,ch in enumerate(row) if ch=='S')
allk=sum(1<<i for i,ch in enumerate('abc') if any(ch in row for row in R))
alld=sum(1<<i for i,ch in enumerate('ABC') if any(ch in row for row in R))
h=[(0,'',S,0,0,0)];seen=set()
MV={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0),'W':(0,0)}
while h:
    t,path,p,keys,doors,bits=heapq.heappop(h)
    if R[p[0]][p[1]]=='X': break
    key=(p,keys,doors,bits,t%5)
    # earliest, lexicographically smallest arrival per state
    if (key,t) in seen or any((key,t-5*i) in seen for i in range(1,t//5+1)): continue
    seen.add((key,t))
    for m,(dr,dc) in MV.items():
        r,c=p[0]+dr,p[1]+dc;ch=R[r][c];nk,nd,nb=keys,doors,bits
        if ch=='#': continue
        nt=t+(3 if ch=='~' and m!='W' else 1)
        if nt>d['time_limit']: continue
        if m!='W':
            if ch in 'abc': nk|=1<<'abc'.index(ch)
            if ch in 'ABC':
                i='ABC'.index(ch)
                if not doors>>i&1:
                    if not(keys>>i&1): continue
                    nd|=1<<i   # key consumed
            if ch in '1234': nb^=1<<'1234'.index(ch)
            if ch=='!' and bits!=15: continue
            if ch=='%' and bits&5!=5: continue
            if ch=='?' and nt%5 not in(0,1): continue
            if ch=='X' and not(keys==allk and doors==alld and bits==15): continue
        heapq.heappush(h,(nt,path+m,(r,c),nk,nd,nb))
a2='%d|%s'%(t,path);assert R[p[0]][p[1]]=='X'
print(a1,a2);open('a12.txt','w').write(a1+'\n'+a2)
