exec(open('chain.py').read())
d=json.loads(open('page10.json').read())['evidence'][0]['json'];p=d['p'];n=17
src=open('q1.py').read();exec(src[src.index('def solve'):src.index('ev=')])
conv=lambda a,b:[sum(a[i]*b[(k-i)%n] for i in range(n))%p for k in range(n)]
rows=[(pr,[[pr[1][(k-i)%n] for i in range(n)],pr[0]]) for pr in d['probes'] for k in range(1)]
def fit(pairs,src_i):
    A=[];b=[]
    for pr in pairs:
        x,y=pr[src_i],pr[1-src_i]
        for k in range(n): A.append([x[(k-i)%n] for i in range(n)]);b.append(y[k])
    return solve(A,b)
def ok(h,src_i): return sum(conv(h,pr[src_i])==pr[1-src_i] for pr in d['probes'])
import random
for si in (1,0):
    for t in range(3000):
        try: h=fit(random.sample(d['probes'],2),si)
        except AssertionError: continue
        if ok(h,si)>len(d['probes'])//2: break
    else: continue
    print('dir',si,ok(h,si),len(d['probes']))
    if si==1: inv=h
    break
if si==0:
    # invert kernel
    inv=solve([[h[(k-i)%n] for i in range(n)] for k in range(n)],[1]+[0]*(n-1))
for name,blocks in (('inv',[conv(inv,t) for t in d['target']]),):
    print(blocks)
    b=bytes(v for bl in blocks for v in bl).rstrip(b'\0');print(b,hashlib.sha256(b).hexdigest()==d['answer_sha256'])
    ans=b.decode()
open('ans10.txt','w').write(ans);r=page(11,ans);print(r[:6000],len(r))
