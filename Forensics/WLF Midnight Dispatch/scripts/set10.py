from common import *
import random,numpy as np
import random
random.seed(1)
R=load(10);o=[x['json'] for x in R[0]['observations']]
K=next(x for x in o if 'trials' in x);S_=next(x for x in o if 'samples' in x)
A=np.array([t[0][1:]+[1] for t in K['trials']],float);y=np.array([t[1]-t[0][0] for t in K['trials']],float);n=len(y)
while True:
    i=random.sample(range(n),9)
    try: s=np.linalg.solve(A[i],y[i])
    except Exception: continue
    c=np.rint(s)
    if np.abs(c[:8]).max()<=3 and abs(c[8])<=50 and (np.abs(A@c-y)<.5).sum()>=n-9: break
co=[1]+[int(v) for v in c[:8]];bias=int(c[8]);Y=S_['samples'];a1=None
for rot in range(len(Y)):
    for sg in (rot,):
        z=Y[sg:]+Y[:sg];h=list(S_['history_oldest_first']);out=[]
        for v in z:
            x=v-bias-sum(co[k]*h[-k] for k in range(1,9))
            if not 0<=x<128: break
            h.append(x);out.append(x)
        if len(out)==len(Y) and zlib.crc32(bytes(out))==S_['message_crc32']: a1=bytes(out).decode()+'|'+','.join(map(str,co+[bias]))
print(a1)
J=R[1]['observations'][0]['json']
lanes=J['transmitted_bits'];N=len(lanes);print(N,type(J['lanes']),J['lanes'])
miss=sorted(k for k,v in J['partial_lengths'].items() if v is None)
sizes=[len(range(i,N,4)) for i in range(4)]
def deint(t):
    out=['']*N;p=0
    for i,s in enumerate(sizes): out[i::4]=t[p:p+s];p+=s
    return ''.join(out)
books=[]
for perm in set(itertools.permutations(J['erased_length_multiset'])):
    L=dict(J['partial_lengths']);L.update(zip(miss,perm))
    code=0;last=0;d={}
    for ch,l in sorted(L.items(),key=lambda kv:(kv[1],kv[0])):
        code<<=l-last;last=l;d[format(code,f'0{l}b')]=ch;code+=1
    if all(len(k)==L[v] for k,v in d.items()): books.append((d,perm))
W=J['burst_windows']
opts=[[(s,l) for l in J['burst_lengths'] for s in range(a,b-l+1)] for a,b in W]
base=int(lanes,2)
for b1 in opts[0]:
    for b2 in opts[1]:
        t=base
        for s,l in (b1,b2): t^=((1<<l)-1)<<(N-s-l)
        bits=deint(format(t,f'0{N}b'))
        for d,perm in books:
            out=[];cur=''
            for ch in bits:
                cur+=ch
                if cur in d: out.append(d[cur]);cur=''
                elif len(cur)>8: break
            if not cur and len(out)==J['plaintext_length'] and zlib.crc32(''.join(out).encode())==J['crc32']:
                a2=''.join(out)+f"|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|"+','.join(f'{c}:{l}' for c,l in zip(miss,perm));print(a2)
advance(10,[a1,a2])
