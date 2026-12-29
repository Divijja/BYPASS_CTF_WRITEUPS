import csv,json,base64,hashlib,zlib,struct,itertools,collections,re
csv.field_size_limit(10**9)
def load(seq):
    R=list(csv.reader(open('r%d.csv'%seq,encoding='utf-8')))[1:]
    out=[]
    for x in R:
        o=json.loads(x[3])
        d={}
        for f in o: d[f['name']]=f['json'] if 'json' in f else base64.b64decode(f['base64']) if 'base64' in f else f
        out.append((x[1],x[2],d))
    return out
def bmp(b):
    off=struct.unpack('<I',b[10:14])[0]; w,h=struct.unpack('<ii',b[18:26]); bpp=struct.unpack('<H',b[28:30])[0]
    assert bpp==24,bpp
    st=(w*3+3)//4*4
    rows=[]
    for y in range(abs(h)):
        o=off+y*st
        rows.append([tuple(b[o+3*x:o+3*x+3]) for x in range(w)])
    if h>0: rows.reverse()
    return rows

def solve_mod(A,b,p):
    A=[list(r)+[v] for r,v in zip(A,b)]; n=len(A[0])-1; piv=[]; r=0
    for c in range(n):
        k=next((i for i in range(r,len(A)) if A[i][c]%p),None)
        if k is None: continue
        A[r],A[k]=A[k],A[r]; iv=pow(A[r][c],-1,p); A[r]=[v*iv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]%p:
                f=A[i][c]; A[i]=[(a-f*x)%p for a,x in zip(A[i],A[r])]
        piv.append(c); r+=1
    if any(A[i][n]%p for i in range(r,len(A))): return None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=A[i][n]
    return x
