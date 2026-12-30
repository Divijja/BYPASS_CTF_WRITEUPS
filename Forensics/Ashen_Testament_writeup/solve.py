"""Ashen Testament: image -> flag.  Usage: python solve.py Ashen_Testament.img"""
import sys,os,struct,zlib,hashlib,json,collections,contextlib,time
import solvers

def sectors(d,magic):
    for i in range(0,len(d),512):
        if d[i:i+4]==magic:yield d[i:i+512]

def recover_dispatch(d):
    """Pair the PLF2 halves with the HIX2 index by SHA-256, then walk the hash chain."""
    index={s[4:82] for s in sectors(d,b'HIX2')};half=[set(),set()]
    for s in sectors(d,b'PLF2'):
        if s[4]<2:half[s[4]].add(s[9:25])
    rec={}
    for h in index:
        prev,digest=h[14:46],h[46:]
        for a in half[0]:
            for b in half[1]:
                payload=bytes(x^y for x,y in zip(a+b,prev))
                if hashlib.sha256(h[:46]+payload).digest()==digest:rec[digest]=(prev,payload)
    cur=d[6:38];chain=[]                       # terminal digest from the image header
    while cur in rec:cur,p=rec[cur];chain.append(p)
    parts=sorted((p[1],p[3:3+p[2]]) for p in chain if p[:1]==b'D')
    return zlib.decompress(b''.join(x for _,x in parts))

def read_archives(d):
    """Reassemble the encrypted archives from CRC-valid PLX4 sectors."""
    G=collections.defaultdict(dict);total={}
    for s in sectors(d,b'PLX4'):
        q,p,n,z=struct.unpack('>4H',s[4:12])
        if z<=496 and zlib.crc32(s[:12+z])==struct.unpack('>I',s[12+z:16+z])[0]:G[q][p]=s[12:12+z];total[q]=n
    return {q:b''.join(G[q][p] for p in range(total[q])) for q in G}

def decrypt(q,data,previous):
    key=hashlib.shake_256(b'AT'+struct.pack('>I',q)+previous).digest(len(data))
    return zlib.decompress(bytes(a^b for a,b in zip(data,key)))   # zlib.error = wrong answer

def unpack(q,x):
    """Write each PLR4 record's files to st/<archive>/<record>/ and return the titles."""
    o=4;r=0;titles=[]
    while o<len(x):
        r+=1;hl,n=struct.unpack('>II',x[o:o+8]);o+=8
        h=json.loads(x[o:o+hl]);o+=hl;titles.append(h['record']);os.makedirs(f'st/{q}/{r}',exist_ok=True)
        with open(f'st/{q}/{r}/puzzle.txt','w',encoding='utf8') as f:f.write(h['record']+'\n\n'+h['specification'])
        for _ in range(n):
            l,z=struct.unpack('>HI',x[o:o+6]);o+=6;name=os.path.basename(x[o:o+l].decode());o+=l
            with open(f'st/{q}/{r}/{name}','wb') as f:f.write(x[o:o+z])
            o+=z
    return titles

def main():
    with open(sys.argv[1],'rb') as f:d=f.read()
    if os.path.exists('work'):sys.exit('work/ already exists: delete it for a clean run')
    os.mkdir('work');os.chdir('work')
    previous=recover_dispatch(d);print(previous.decode());archives=read_archives(d)
    for q in range(1,len(archives)+1):
        x=decrypt(q,archives[q],previous)
        if x[:4]!=b'PLR4':print('\nFLAG:',x.decode());return
        titles=unpack(q,x);t=time.time()
        with open('solver_log.txt','a',encoding='utf8') as log,contextlib.redirect_stdout(log):
            for name in sorted(n for n in vars(solvers) if n.startswith(f'stage{q:02d}')):print('##',name);getattr(solvers,name)()
        ans=[]
        for r in range(1,len(titles)+1):
            with open(f'{q}.{r}.ans','rb') as f:ans.append(f.read())
        previous=b'\n'.join(ans);print(f'{q:2d}  {" / ".join(titles)}  ({time.time()-t:.1f}s)',flush=True)

if __name__=='__main__':main()
