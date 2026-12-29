import sys,struct,zlib,json,hashlib,re,itertools,os
o=sys.argv[2]
d=open(sys.argv[1],'rb').read(); e=54+98304; n=struct.unpack('>I',d[e+4:e+8])[0]; p=e+8+n
pk=[]
while p<len(d):
    l=struct.unpack('>I',d[p:p+4])[0]; pk.append(d[p+4:p+4+l]); p+=4+l
dispatch=open(o+'/dispatch.bin','rb').read()
ans=json.load(open(o+'/answers.json')) if os.path.exists(o+'/answers.json') else []
def rec(k):
    prev=dispatch if k==0 else '\n'.join(ans[k-1]).encode()
    ks=hashlib.shake_256(b'SN'+struct.pack('>I',k+1)+prev).digest(len(pk[k]))
    return zlib.decompress(bytes(i^j for i,j in zip(pk[k],ks))).decode()
for k in range(len(ans)+1):
    if k<len(pk):
        try: open(o+f'/rec{k+1}.html','w',encoding='utf-8').write(rec(k)); 
        except Exception as ex: print('FAIL at',k+1,ex); break
if len(ans)<len(pk):
    import html
    t=open(o+f'/rec{len(ans)+1}.html',encoding='utf-8').read()
    print('=== record',len(ans)+1,len(t))
    for art in re.findall(r'<article>(.*?)</article>',t,re.S):
        print('----',html.unescape(re.sub(r'<script.*?</script>','',art,flags=re.S)))
        for s in re.findall(r'<script type="application/json">(.*?)</script>',art,re.S):
            for f in json.loads(s):
                j=f.get('json'); print(f.get('name'), {k:str(v)[:250] for k,v in j.items()} if isinstance(j,dict) else str(j or f)[:600])
else: print(dispatch, ans[-1])
