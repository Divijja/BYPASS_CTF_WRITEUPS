from ac import *; from lib import *; import itertools,zlib
C=folio(6)['cryptograms']
d=C[0]['observations'][0]['json']
tx=[int(c) for c in d['transmitted_bits']];n=len(tx)
order=[i for l in range(4) for i in range(l,n,4)]
miss=sorted(k for k,v in d['partial_lengths'].items() if v is None)
(a0,a1),(b0,b1)=d['burst_windows']
bursts=lambda a,b:[(s,L) for L in d['burst_lengths'] for s in range(a,b-L+1)]
sols=[]
for perm in set(itertools.permutations(d['erased_length_multiset'])):
    ln=dict(d['partial_lengths']);ln.update(zip(miss,perm))
    code=0;prev=0;tab={}
    for l,ch in sorted((l,c) for c,l in ln.items()):
        code<<=l-prev;prev=l;tab[(l,code)]=ch;code+=1
    for u in bursts(a0,a1):
        for w in bursts(b0,b1):
            t=tx[:]
            for s,L in (u,w):
                for i in range(s,s+L): t[i]^=1
            bits=[0]*n
            for i,pos in enumerate(order): bits[pos]=t[i]
            out=[];c=0;l=0
            for k,bt in enumerate(bits):
                c=c*2+bt;l+=1
                ch=tab.get((l,c))
                if ch: out.append(ch);c=0;l=0
                elif l>12: break
                if len(out)>d['plaintext_length']: break
            if l==0 and len(out)==d['plaintext_length']:
                s=''.join(out)
                if zlib.crc32(s.encode())==d['crc32']: sols.append((s,u,w,perm))
print(len(sols))
s,u,w,perm=sols[0]
check(6,0,'%s|%d:%d,%d:%d|'%(s,*u,*w)+','.join('%s:%d'%(k,v) for k,v in zip(miss,perm)))
d=C[1]['observations'][0]['json'];p=d['p']
c=d['coefficients']
check(6,1,','.join(str(x) for x in range(p) if peval(c,x,p)==0))
