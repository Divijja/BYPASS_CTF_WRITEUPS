import sys,struct,zlib,json,hashlib,re,html,os,importlib,traceback
sys.path.append(sys.argv[3])
import solvers
src=open(sys.argv[1],'rb').read(); o=sys.argv[2]; e=54+98304; n=struct.unpack('>I',src[e+4:e+8])[0]; p=e+8+n
pk=[]
while p<len(src):
    l=struct.unpack('>I',src[p:p+4])[0]; pk.append(src[p+4:p+4+l]); p+=4+l
dispatch=open(o+'/dispatch.bin','rb').read()
cf=o+'/cache.json'; cache=json.load(open(cf)) if os.path.exists(cf) else {}
prev=dispatch
for k in range(len(pk)):
    ks=hashlib.shake_256(b'SN'+struct.pack('>I',k+1)+prev).digest(len(pk[k]))
    pt=zlib.decompress(bytes(i^j for i,j in zip(pk[k],ks))).decode('utf-8','replace')
    if k==len(pk)-1: print('=== TERMINAL'); print(pt); break
    open(o+f'/rec{k+1}.html','w',encoding='utf-8').write(pt)
    arts=re.findall(r'<article>(.*?)</article>',pt,re.S); answers=[]; stop=False
    print('== record',k+1,flush=True)
    for i,a in enumerate(arts):
        title=html.unescape(re.search(r'<h2>(.*?)</h2>',a,re.S)[1]); txt=html.unescape(re.sub(r'<script.*?</script>','',a,flags=re.S))
        F={f['name']:(f['json'] if 'json' in f else f) for s in re.findall(r'<script type="application/json">(.*?)</script>',a,re.S) for f in json.loads(s)}
        key=f'{k}:{i}'
        if key in cache: answers.append(cache[key]); continue
        fn=getattr(solvers,re.sub(r'\W+','_',title.lower()),None)
        if fn is None:
            print('NEED',title); print(txt)
            for nm,v in F.items(): print(nm,{kk:str(vv)[:250] for kk,vv in v.items()} if isinstance(v,dict) else str(v)[:600])
            stop=True; continue
        try: ans=fn(txt,F)
        except Exception:
            print('ERR',title); traceback.print_exc(); stop=True; continue
        print('  ',title,'->',ans[:100],flush=True); cache[key]=ans; answers.append(ans); json.dump(cache,open(cf,'w'))
    if stop: break
    prev='\n'.join(answers).encode()
