from chain import *; from util import *
import collections,time
A,B=load(32)['cryptograms']
o=obs(A);L=o['short-reads.json']['length'];br=o['paired-reads.json']['bridges'];K=17
rc=lambda s:s[::-1].translate(str.maketrans('ACGT','TGCA'))
cnt=collections.Counter(min(r,rc(r)) for r in o['short-reads.json']['reads'])
mult={k:int(v/6+.5) for k,v in cnt.items() if int(v/6+.5)>0}
print(sum(mult.values()),L,len(br))
anchor=o['short-reads.json']['anchor']
# compress: depth-first walk over the oriented de Bruijn graph
left=dict(mult);can=lambda s:min(s,rc(s))
seq=[anchor];left[can(anchor)]-=1;sols=[];t0=time.time()
pairs=[(b['left'],b['right'],b['start_distance']) for b in br]
def check():
    n=len(seq);pos=collections.defaultdict(list)
    for i,s in enumerate(seq): pos[s].append(i)
    return all(any(seq[(i+d)%n]==r for i in pos.get(l,[])) or any(seq[(i+d)%n]==rc(l) for i in pos.get(rc(r),[])) for l,r,d in pairs)
def options(s):
    return [s[1:]+c for c in 'ACGT' if left.get(can(s[1:]+c),0)>0]
stack=[iter(options(anchor))]
while stack:
    if len(seq)==L:
        if seq[-1][1:]==anchor[:-1] and check():
            text=anchor+''.join(s[-1] for s in seq[1:]);text=text[:L]
            if text not in sols: sols.append(text);print('sol',len(sols))
            if len(sols)>3: break
        nxt=None
    else: nxt=next(stack[-1],None)
    if nxt is None:
        stack.pop()
        if not stack: break
        left[can(seq.pop())]+=1
        continue
    if left[can(nxt)]<=0: continue
    left[can(nxt)]-=1;seq.append(nxt);stack.append(iter(options(nxt)) if len(seq)<L else iter(()))
    if time.time()-t0>400: break
print(len(sols),time.time()-t0)
a1=sols[0]
o=obs(B);c=o['card.json']
m,b=next((m,b) for m in range(1,256,2) for b in range(256) if sum((m*x+b)%256==y for x,y in c['calibration'])>=len(c['calibration'])-6)
data=base64.b64decode(o['capture.bin']);inv=pow(m,-1,256);prev=c['initial_feedback'];out=bytearray()
for y in data: out.append(((y-b)*inv%256)^prev);prev=y
print(sha(bytes(out))==c['archive_sha256']);a2=out[256:304].decode();print(a2)
if len(sols)==1: submit(32,[a1,a2])
