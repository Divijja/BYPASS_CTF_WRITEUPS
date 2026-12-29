import sys,json,zlib,struct,hashlib;sys.path.append('.');import L
P=L.load(9);F=P[0][1];card=json.loads(F['directory-card.json']);B=[]
for n,b in F.items():
    if not n.startswith('frag'):continue
    for rev in 'AB':
        if rev=='A':par,o,ln,crc=struct.unpack('<BBHI',b[:8])
        else:crc,o,par,ln=struct.unpack('>IBBH',b[:8])
        if ln!=len(b)-8 or ln%2:continue
        d=bytes(x^((par^(o*29))&255) for x in b[8:]);prev=0;out=bytearray();ok=True
        for i in range(0,len(d),2):
            c,v=(d[i],d[i+1]) if rev=='A' else (d[i+1],d[i])
            if not c:ok=False;break
            for _ in range(c):prev^=v;out.append(prev)
        if ok and zlib.crc32(out)==crc:B.append((par,o,crc,bytes(out)))
N=int(card['blocks']);print(len(B),N)
def dfs(i,tag,acc,last):
    if i==N:
        x=b''.join(acc)
        return x if last==int(card['terminal_crc32']) and hashlib.sha256(x).hexdigest()==card['archive_sha256'] else None
    for p,o,c,d in B:
        if p==tag and o==i%8:
            r=dfs(i+1,c&255,acc+[d],c)
            if r:return r
a0=dfs(0,0,[],None);print(a0[:200]);a0=a0.decode()
j=json.loads(P[1][1]['job-shop.json']);J=j['jobs'];n=len(J);best=[10**9,None]
def go(idx,jr,mr,seq):
    if len(seq)==15:
        if max(jr)<best[0]:best[:]=[max(jr),seq]
        return
    lb=max(jr[k]+sum(d for _,d in J[k][idx[k]:]) for k in range(n))
    load=list(mr)
    for k in range(n):
        for m,d in J[k][idx[k]:]:load[m]+=d
    if max(lb,max(load))>=best[0]:return
    for k in range(n):
        if idx[k]<3:
            m,d=J[k][idx[k]];e=max(jr[k],mr[m])+d
            i2=idx[:];j2=jr[:];m2=mr[:];i2[k]+=1;j2[k]=e;m2[m]=e
            go(i2,j2,m2,seq+[k])
go([0]*n,[0]*n,[0]*int(j['machines']),[])
L.save(9,a0+'\n'+f'{best[0]}|'+','.join(map(str,best[1])))
