from lib import *
e=json.load(open('n19.txt'))['evidence'][0]['json'];A,L=e['aliases'],e['locations']
c=[{i for i,(_,l) in enumerate(L) if sum(x!=y for x,y in zip(s,l))==11} for _,s in A];print(c)
def r(asg):
    left=[i for i in range(len(A)) if i not in asg]
    if not left: yield dict(asg);return
    i=min(left,key=lambda i:len(c[i]-set(asg.values())))
    for l in c[i]-set(asg.values()): yield from r({**asg,i:l})
for s in r({}):
    a=','.join(L[s[i]][0] for i in range(len(A)));t=unlock(20,a);print(a)
    if t: open('a19','w').write(a);print(t);break
