import sys,json,re,zlib,hashlib,struct,pickle,os
OUT=os.environ.get('OUTD') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','output')
C,anc,recs=pickle.load(open(OUT+'/recs.pkl','rb'))
def opn(k,prev):
    r=recs[k-1];s=hashlib.shake_256(C['domain'].encode()+struct.pack('>I',k)+prev.encode()).digest(len(r))
    return zlib.decompress(bytes(a^b for a,b in zip(r,s)))
def parse(o):
    if o[:4]!=b'FWR3': return [('RAW',o)]
    p=4;L=[]
    while p<len(o):
        n=struct.unpack('>I',o[p+4:p+8])[0];L.append((o[p:p+4].decode(),o[p+8:p+8+n]));p+=8+n
    return L
def show(k,lim=1800):
    for t,b in parse(open(f'{OUT}/r{k}.bin','rb').read()):
        if t=='SPEC':print('=== SPEC',b.decode())
        elif t=='DATA':
            for f in json.loads(b):
                s=json.dumps(f,separators=(',',':'));print('--- DATA',len(s),{a:(type(x).__name__) for a,x in f.items()},s[:lim],'...',s[-300:] if len(s)>lim else '')
        else:print(t,b[:3000])
def files(k):
    G=[]
    for t,b in parse(open(f'{OUT}/r{k}.bin','rb').read()):
        if t=='SPEC':G.append((b.decode(),{}))
        else:
            for f in json.loads(b):G[-1][1][f['name']]=f.get('json',f)
    return G
def nxt(k,ans):
    a='\n'.join(ans);open(f'{OUT}/a{k}.txt','w',newline='').write(a)
    try:o=opn(k+1,a)
    except Exception as e:print('FAIL',e);return
    open(f'{OUT}/r{k+1}.bin','wb').write(o);print('OPENED',k+1);show(k+1)
import itertools as _it
def nxtalt(k,alts):
    """alts: list of lists of candidate answers"""
    for a in _it.product(*alts):
        try:opn(k+1,'\n'.join(a))
        except Exception:continue
        print('variant',a);return nxt(k,list(a))
    print('NO VARIANT OPENS')
def solvep(A,B,p):
    n=len(A);M=[list(a)+list(b) for a,b in zip(A,B)]
    for c in range(n):
        q=next((i for i in range(c,n) if M[i][c]%p),None)
        if q is None:return None
        M[c],M[q]=M[q],M[c];v=pow(M[c][c],-1,p);M[c]=[x*v%p for x in M[c]]
        for i in range(n):
            if i!=c and M[i][c]:
                f=M[i][c];M[i]=[(x-f*y)%p for x,y in zip(M[i],M[c])]
    return [m[n:] for m in M]
def chk(s,O):return hashlib.sha256(s.encode()).hexdigest()==O['answer_sha256']
def sh(k,d=0):
    for s,F in files(k):
        print('##',s[:60])
        def r(x,ind,n):
            if isinstance(x,dict):
                for a,b in x.items():print(' '*ind+a,type(b).__name__,len(b) if hasattr(b,'__len__') else '',str(b)[:n]);
        for n,j in F.items():print(n);r(j,2,200)
from collections import Counter
def permmask(pr,n):
    """y[j]=x[p]^m"""
    out=[]
    for j in range(n):
        b=max((Counter(x[i]^y[j] for x,y in pr).most_common(1)[0][::-1]+(i,)) for i in range(n));out.append((b[2],b[1],len(pr)-b[0]))
    print('permmask',out);return [o[:2] for o in out]
def unpm(P,y):
    x=[None]*len(P)
    for (i,m),v in zip(P,y):x[i]=None if v is None else v^m
    return x
