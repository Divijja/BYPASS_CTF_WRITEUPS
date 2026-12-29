import json,struct,hashlib,hmac,zlib,itertools
d=open('/mnt/user-data/uploads/Cordyceps_Transmission.dat','rb').read()
o,end=json.JSONDecoder().raw_decode(d[8:].decode('latin1'))
ct=d[8+end:]
par=lambda x:bin(x).count('1')&1
def clmul(a,b):
    r=0;i=0
    while a>>i:
        if a>>i&1:r^=b<<i
        i+=1
    return r
def pack(bits):
    return bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
out=[]
for n,r in enumerate(o['records']):
    m=r['mode']
    if n<5:
        k=r['message_bits']
        def enc(v):
            if n==0:
                p=[0]*9
                for j,pos in enumerate([3,5,6,7]):p[pos]=v>>j&1
                for q in (1,2,4):p[q]=sum(p[i] for i in range(1,8) if i&q and i!=q)&1
                p[8]=sum(p[1:8])&1
                return sum(p[i]<<(i-1) for i in range(1,9))
            if n in(1,2):return clmul(v,r['generator'])
            if n==3:return sum((par((v&31)&x)^(v>>5&1))<<x for x in range(32))
            c=0
            for i in range(k):
                if v>>i&1:c^=r['basis'][i]
            return c
        cw=[enc(v) for v in range(1<<k)]
        bits=[];errs=[]
        for w in r['words']:
            ds=sorted((bin(c^w).count('1'),v) for v,c in enumerate(cw))
            errs.append((ds[0][0],ds[1][0]))
            bits+=[int(c) for c in format(ds[0][1],'0%db'%k)]
        if r['pad_bits']:bits=bits[:-r['pad_bits']]
        print(errs,len(bits))
        b=pack(bits)
    elif n==5:
        obs=r['bits'];best={0:(0,[])}
        for t in range(len(obs)//2):
            new={}
            for s,(c,p) in best.items():
                for v in (0,1):
                    z=((s<<1)|v)&7
                    e=[par(z&7),par(z&5)]
                    cand=(c+(e[0]!=obs[2*t])+(e[1]!=obs[2*t+1]),p+[v])
                    ns=z&3
                    if ns not in new or cand<new[ns]:new[ns]=cand
            best=new
        c,p=best[0];print('conv err',c,len(p),p[-2:])
        b=pack(p[:-2])
    elif n==6:
        P=257;rows=r['rows'];N=len(rows)
        e=(N-14)//2
        A=[]
        for x,y in rows:
            A.append([pow(x,j,P) for j in range(14+e)]+[(-y*pow(x,j,P))%P for j in range(e)]+[y*pow(x,e,P)%P])
        cols=14+2*e;rk=0;piv=[]
        for c in range(cols):
            pr=next((i for i in range(rk,N) if A[i][c]),None)
            if pr is None:continue
            A[rk],A[pr]=A[pr],A[rk];inv=pow(A[rk][c],-1,P);A[rk]=[a*inv%P for a in A[rk]]
            for i in range(N):
                if i!=rk and A[i][c]:
                    f=A[i][c];A[i]=[(a-f*bb)%P for a,bb in zip(A[i],A[rk])]
            piv.append(c);rk+=1
        sol=[0]*cols
        for i,c in enumerate(piv):sol[c]=A[i][-1]
        Q=sol[:14+e];E_=sol[14+e:]+[1]
        q=[0]*14
        for i in range(13,-1,-1):
            q[i]=Q[i+e]
            for j,ev in enumerate(E_):Q[i+j]=(Q[i+j]-q[i]*ev)%P
        assert not any(Q)
        b=bytes(q)
    elif n==7:
        dg=[max(set(w),key=w.count) for w in r['words']]
        b=bytes(dg[i]*64+dg[i+1]*16+dg[i+2]*4+dg[i+3] for i in range(0,len(dg),4))
    elif n==8:
        b=b''
        for t in r['tiles']:
            rr=[i for i in range(5) if sum(t[i])&1];cc=[j for j in range(5) if sum(t[i][j] for i in range(5))&1]
            assert len(rr)==len(cc)<=1
            if rr:t[rr[0]][cc[0]]^=1
            b+=pack([t[i][j] for i in range(4) for j in range(4)])
    elif n==9:
        L=r['lengths'];code=0;prev=0;tab={}
        for l,s in sorted((l,s) for s,l in enumerate(L)):
            code<<=l-prev;tab[format(code,'0%db'%l)]=s;code+=1;prev=l
        cur='';nib=[]
        for ch in r['bits']:
            cur+=ch
            if cur in tab:nib.append(tab[cur]);cur=''
        print('left',repr(cur),len(nib))
        b=bytes(nib[i]*16+nib[i+1] for i in range(0,len(nib),2))
    else:
        b=b''
        for row in r['rows']:
            s=[v for v in range(256) if all(par(v&row['masks'][i])==bit for i,bit in row['present'])]
            assert len(s)==1,s
            b+=bytes(s)
    print(n,m,b)
    out.append(b)
tok=b''.join(out)
print(tok)
for t in [tok,tok.hex().encode()]:
    key=hashlib.sha256(t).digest();nonce=bytes.fromhex(o['archive']['nonce'])
    ks=b''.join(hmac.new(key,nonce+struct.pack('>I',i),'sha256').digest() for i in range(len(ct)//32+1))
    pt=bytes(a^b for a,b in zip(ct,ks))
    try:pt=zlib.decompress(pt)
    except Exception as ex:print(ex);continue
    print(len(pt),hashlib.sha256(pt).hexdigest()==o['archive']['sha256'])
    open('out.bin','wb').write(pt)
