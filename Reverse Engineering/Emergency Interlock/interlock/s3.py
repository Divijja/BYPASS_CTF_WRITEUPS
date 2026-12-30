import itertools,zlib
exec(open('nx.py').read())
e=json.load(open('n3.json'))['evidence'][0]['json']
tb=e['transmitted_bits'];M=len(tb)
flip=lambda s,a,l:s[:a]+''.join('10'[int(c)] for c in s[a:a+l])+s[a+l:]
def deint(s):
    out=[""]*M;p=0
    for k in range(4):
        for i in range(k,M,4): out[i]=s[p];p+=1
    return ''.join(out)
opts=[[(a,l) for l in e['burst_lengths'] for a in range(w0,w1-l+1)] for w0,w1 in e['burst_windows']]
unk=[c for c,v in e['partial_lengths'].items() if v is None]
tables=[]
for p in set(itertools.permutations(e['erased_length_multiset'])):
    L=dict(e['partial_lengths']);L.update(zip(unk,p))
    code=0;prev=0;T={}
    for c in sorted(L,key=lambda c:(L[c],c)):
        code<<=L[c]-prev;prev=L[c]
        if code>=1<<prev: break
        T[format(code,'0%db'%prev)]=c;code+=1
    else: tables.append((dict(zip(unk,p)),T))
sols=[]
for x in opts[0]:
    s1=flip(tb,*x)
    for y in opts[1]:
        bits=deint(flip(s1,*y))
        for u,T in tables:
            cur='';o=[]
            for b in bits:
                cur+=b
                if cur in T:o.append(T[cur]);cur=''
                elif len(cur)>9:break
            if not cur and len(o)==e['plaintext_length'] and zlib.crc32(''.join(o).encode())==e['crc32']:
                sols.append(''.join(o)+'|'+f'{x[0]}:{x[1]},{y[0]}:{y[1]}|'+','.join(f'{c}:{u[c]}' for c in sorted(u)))
print(sols)
submit(4,sols[0])
