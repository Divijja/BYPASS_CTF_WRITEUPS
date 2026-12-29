import sys,hashlib,zlib,csv,base64,json,collections
sys.path.insert(0,'.')
from lib import load
csv.field_size_limit(10**9)
n=int(sys.argv[1]); sys.stdout.reconfigure(encoding='utf-8')
arc=collections.defaultdict(dict)
for x in csv.reader(open('Cordyceps_Census.csv',encoding='utf-8')):
    if x[0]=='archive':
        s,p,t=map(int,x[1].split(':')); arc[s][p]=x[2]
if n in arc:
    data=base64.b64decode(''.join(arc[n][i] for i in sorted(arc[n])))
    prev=open('a%d.txt'%(n-1),encoding='utf-8').read()
    ks=hashlib.shake_256(b'CC'+n.to_bytes(4,'big')+prev.encode()).digest(len(data))
    t=zlib.decompress(bytes(a^b for a,b in zip(data,ks))).decode()
    open('r%d.csv'%n,'w',newline='',encoding='utf-8').write(t)
    for name,spec,d in load(n):
        print('==',name); print(spec)
        for k,v in d.items(): print(' >',k,len(v) if isinstance(v,bytes) else json.dumps(v)[:700])
