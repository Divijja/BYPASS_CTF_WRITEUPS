import json,zlib,hashlib,base64,struct
o=json.load(open('out.bin'));P=257
def bw(rows,k):
    rows=[r for r in rows if r[1] is not None];N=len(rows);e=5
    A=[[pow(x,j,P) for j in range(k+e)]+[-y*pow(x,j,P)%P for j in range(e)]+[y*pow(x,e,P)%P] for x,y in rows]
    cols=k+2*e;rk=0;piv=[]
    for c in range(cols):
        pr=next((i for i in range(rk,N) if A[i][c]),None)
        if pr is None:continue
        A[rk],A[pr]=A[pr],A[rk];inv=pow(A[rk][c],-1,P);A[rk]=[a*inv%P for a in A[rk]]
        for i in range(N):
            if i!=rk and A[i][c]:
                f=A[i][c];A[i]=[(a-f*b)%P for a,b in zip(A[i],A[rk])]
        piv.append(c);rk+=1
    s=[0]*cols
    for i,c in enumerate(piv):s[c]=A[i][-1]
    Q=s[:k+e];El=s[k+e:]+[1];q=[0]*k
    for i in range(k-1,-1,-1):
        q[i]=Q[i+e]
        for j,v in enumerate(El):Q[i+j]=(Q[i+j]-q[i]*v)%P
    assert not any(Q)
    return q
msg=bytes(c for b in o['blocks'] for c in bw(b,8))[:57]
print(msg,zlib.crc32(msg),o['configuration']['dispatch_crc'])
def dec(i,prev):
    c=base64.b64decode(o['archive'][i-1])
    ks=hashlib.shake_256(b'SC'+struct.pack('>I',i)+prev).digest(len(c))
    return zlib.decompress(bytes(a^b for a,b in zip(c,ks)))

import hashlib,sys
def load(n): return json.load(open(f'r{n}.json'))['cryptograms']
def ob(c,i=0):
    o=c['observations'][i]
    return o['json'] if 'json' in o else base64.b64decode(o['base64'])
def nxt(n,a,b):
    p=dec(n+1,(a+'\n'+b).encode()); open(f'r{n+1}.json','wb').write(p); open(f'a{n}.txt','w').write(a+'\n'+b)
    print('opened',n+1)
    for c in json.loads(p).get('cryptograms',[]):
        print('##',c['record'],'\n',c['specification'])
        for o in c['observations']:
            s=json.dumps(o.get('json',o.get('base64')));print(o['name'],len(s),s[:350])
