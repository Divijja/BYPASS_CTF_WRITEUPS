import sys,json,zlib;sys.path.append('.');import L
P=L.load(8);F=P[0][1];j=json.loads(F['capture.json']);K=json.loads(F['codebook-calibration.json']);print(list(K))
def enc(n):
    d=[(n>>(3-i))&1 for i in range(4)];w=[0]*8
    for p,v in zip((3,5,6,7),d):w[p]=v
    for p in (1,2,4):w[p]=sum(w[q] for q in (3,5,6,7) if q&p)&1
    return w[1:]
T=K['training'];idx=[];pol=[]
for i in range(7):
    e,k,q=min((sum(enc(n)[k]^q!=b[i] for n,b in T),k,q) for k in range(7) for q in (0,1));idx.append(k);pol.append(q);print(e,k,q,len(T))
assert len(set(idx))==7
W=int(j['word_count']);bits=j['bits'];order=j['planes'];tag={t['tag']:t['actual_plane'] for t in K['plane_tags']};pl={}
for n,t in enumerate(order):pl[tag[t]]=bits[n*W:(n+1)*W]
nib=[]
for w in range(W):
    obs=[int(pl[i][w]) for i in range(7)]
    d,n=min((sum(enc(n)[idx[i]]^pol[i]!=obs[i] for i in range(7)),n) for n in range(16));assert d<=1;nib.append(n)
by=bytes(nib[i]<<4|nib[i+1] for i in range(0,W,2));assert zlib.crc32(by[:-4])==int.from_bytes(by[-4:],'big')
a0=by[:-4].decode()+'|'+','.join(map(str,idx))+'|'+''.join(map(str,pol))
j=json.loads(P[1][1]['binary-calibration.json']);N=1<<20;M=[];C=[]
for bit in range(20):
    v=[0]*N
    for x,y in j['traces']:v[x]+=-1 if y>>bit&1 else 1
    h=1
    while h<N:
        for s in range(0,N,2*h):
            a=v[s:s+h];b=v[s+h:s+2*h];v[s:s+h]=[p+q for p,q in zip(a,b)];v[s+h:s+2*h]=[p-q for p,q in zip(a,b)]
        h*=2
    m=max(range(N),key=lambda i:abs(v[i]));c=int(v[m]<0)
    err=sum((bin(x&m).count('1')&1)^c!=(y>>bit&1) for x,y in j['traces']);M.append(m);C.append(c);print(bit,m,c,err,len(j['traces']),flush=True)
    assert err<=int(j['max_faults_per_output_bit'])
def inv(y):
    eq=[(M[i],(y>>i&1)^C[i]) for i in range(20)]
    for col in range(20):
        p=next(k for k in range(col,20) if eq[k][0]>>col&1);eq[col],eq[p]=eq[p],eq[col]
        for k in range(20):
            if k!=col and eq[k][0]>>col&1:eq[k]=(eq[k][0]^eq[col][0],eq[k][1]^eq[col][1])
    return sum(eq[i][1]<<i for i in range(20))
L.save(8,a0+'\n'+','.join(f'{inv(y):05x}' for y in j['capture']))
