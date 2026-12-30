from chain import *
import base64,numpy as np
B=rec(7)
o={x['name']:x for x in B[0]['observations']};j=o['receiver.json']['json']
print({k:v for k,v in j.items() if k!='chip_candidates'},len(j['chip_candidates']));print(B[0]['specification'])
p=np.frombuffer(base64.b64decode(o['pilot.i16']['base64']),'<i2');c=np.frombuffer(base64.b64decode(o['capture.i16']['base64']),'<i2').astype(float)
runs=np.diff(np.r_[0,np.flatnonzero(np.diff(p))+1,len(p)]);print(list(runs[:30]),len(c))

codes=np.array(j['chip_candidates']);sync=np.array([1 if b=='1' else -1 for b in j['sync']])
cs=np.r_[0,np.cumsum(c)];res=[]
NS=16+504
for base in (2,3,4):
    for pp in (13,17,19,23):
        ln=np.array([base+((i+1)%pp==0) for i in range(NS*31)]);bd=np.r_[0,np.cumsum(ln)]
        if bd[-1]>len(c):continue
        for k,code in enumerate(codes):
            tm=np.outer(sync,code).ravel()
            for s in range(0,min(513,len(c)-bd[-1]+1)):
                ch=cs[s+bd[1:497]]-cs[s+bd[:496]]
                v=ch@tm/bd[496]
                res.append((abs(v),v,base,pp,k,s))
res.sort(reverse=True)
top=[]
for r in res:
    if all(not(r[4]==t[4] and abs(r[5]-t[5])<20) for t in top):
        top.append(r)
    if len(top)>=6:break
for r in top:
    _,v,base,pp,k,s=r
    ln=np.array([base+((i+1)%pp==0) for i in range(NS*31)]);bd=np.r_[0,np.cumsum(ln)]
    ch=cs[s+bd[1:]]-cs[s+bd[:-1]];sym=ch.reshape(NS,31)@codes[k]*np.sign(v)
    bits=(sym>0).astype(int)
    pay=bits[16:];cw=pay.reshape(7,72).T
    nib=[];fx=0
    for w in cw:
        w=list(w);syn=0
        for i in range(7):
            if w[i]:syn^=i+1
        if syn:w[syn-1]^=1;fx+=1
        nib.append(w[2]*8+w[4]*4+w[5]*2+w[6])
    by=bytes(nib[i]*16+nib[i+1] for i in range(0,72,2))
    ok=zlib.crc32(by[:32]).to_bytes(4,'big')==by[32:]
    print(r[:1],base,pp,k,s,fx,by,ok,''.join(map(str,bits[:16])))
    if ok:a1=by[:32].decode()
j=B[1]['observations'][0]['json'];print(list(j))
a,b=j['first'],j['second'];S=j['substitution'];D=j['deletion'];I=j['insertion'];n,mm=len(a),len(b)
V=[[0]*(mm+1) for _ in range(n+1)]
for i in range(n,-1,-1):
    for k in range(mm,-1,-1):
        if i==n and k==mm:continue
        opts=[]
        if i<n:opts.append(D[a[i]]+V[i+1][k])
        if k<mm:opts.append(I[b[k]]+V[i][k+1])
        if i<n and k<mm:opts.append(S[a[i]][b[k]]+V[i+1][k+1])
        V[i][k]=min(opts)
i=k=0;ops=''
while i<n or k<mm:
    if i<n and V[i][k]==D[a[i]]+V[i+1][k]:ops+='D';i+=1
    elif k<mm and V[i][k]==I[b[k]]+V[i][k+1]:ops+='I';k+=1
    else:ops+='M';i+=1;k+=1
a2=f'{V[0][0]}|{ops}';print(a1,a2)
save(7,[a1,a2]);show(rec(8),700)
