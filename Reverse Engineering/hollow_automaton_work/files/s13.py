def telegraph(D,spec):
    d=D['telegraph.json'];L=d['partial_lengths'];unk=sorted(c for c in L if L[c] is None)
    tx=[int(c) for c in d['transmitted_bits']];n=len(tx);lanes=d['lanes']
    order=[i for l in range(lanes) for i in range(l,n,lanes)]
    wins=[[(s,l) for l in d['burst_lengths'] for s in range(a,b-l+1)] for a,b in d['burst_windows']]
    tables=[]
    for perm in set(itertools.permutations(d['erased_length_multiset'])):
        T=dict(L);T.update(zip(unk,perm));code=0;prev=0;tab={}
        for ch,l in sorted(T.items(),key=lambda x:(x[1],x[0])):
            code<<=l-prev;tab[format(code,'0%db'%l)]=ch;code+=1;prev=l
        tables.append((tab,T))
    res=set()
    for s1,l1 in wins[0]:
        for s2,l2 in wins[1]:
            b=tx[:]
            for i in list(range(s1,s1+l1))+list(range(s2,s2+l2)):b[i]^=1
            o=[0]*n
            for k,i in enumerate(order):o[i]=b[k]
            s=''.join(map(str,o))
            for tab,T in tables:
                out=[];cur=''
                for c in s:
                    cur+=c
                    if cur in tab:out.append(tab[cur]);cur=''
                    elif len(cur)>9:break
                if not cur and len(out)==d['plaintext_length']:
                    t=''.join(out)
                    if zlib.crc32(t.encode())==d['crc32']:
                        res.add('%s|%d:%d,%d:%d|%s'%(t,s1,l1,s2,l2,','.join('%s:%d'%(c,T[c]) for c in unk)))
    assert len(res)==1,res;return res.pop()
SOLVERS['Broken Telegraph: Lost Codebook']=telegraph
def trellis(D,spec):
    cap=D['capture.json'];tr=D['known-experiments.json']['training']
    par=[bin(i).count('1')&1 for i in range(32)]
    xs=[];
    for t in tr:
        h=0;l=[]
        for c in t['input']:x=(h<<1)|int(c);l.append(x);h=x&15
        xs.append(l)
    M=[];Pp=[]
    for ch in range(3):
        _,m,q=min((sum((par[x&m]^q)!=int(t['output'][3*i+ch]) for t,l in zip(tr,xs) for i,x in enumerate(l)),m,q) for m in range(1,32) for q in(0,1))
        M.append(m);Pp.append(q)
    out=[''.join(str(par[x&M[c]]^Pp[c]) for c in range(3)) for x in range(32)]
    e=cap['encoded'];best={0:(0,0)}
    nb=len(e)//3
    for i in range(nb):
        r=e[3*i:3*i+3];new={}
        for h,(cost,path) in best.items():
            for b in((0,1) if i<nb-4 else (0,)):
                x=(h<<1)|b;c=cost+sum(a!=z for a,z in zip(out[x],r));v=(c,path*2+b)
                if x&15 not in new or v<new[x&15]:new[x&15]=v
        best=new
    bits=format(best[0][1],'0%db'%nb)[:-4];by=bytes(int(bits[i:i+8],2) for i in range(0,len(bits),8))
    assert zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big')
    return by[:-4].decode()+'|'+','.join(map(str,M))+'|'+''.join(map(str,Pp))
SOLVERS['Trellis Echo']=trellis
