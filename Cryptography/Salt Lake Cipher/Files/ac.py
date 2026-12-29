import json,hashlib,zlib,os
j=json.load(open('archive/restored.json'));E=j['archive']['entries']
def openent(seq,prev):
    c=bytes.fromhex(E[seq-1])
    s=hashlib.shake_256(b'AC'+seq.to_bytes(4,'big')+prev.encode()).digest(len(c))
    return zlib.decompress(bytes(a^b for a,b in zip(c,s))).decode()

def ans_all():
    return json.load(open('ans.json')) if os.path.exists('ans.json') else {}
def prev_for(f):
    if f==1: return open('dispatch.txt').read()
    return '\n'.join(ans_all()[str(f-1)])
def folio(f):
    t=openent(f,prev_for(f))
    open('folio%d.json'%f,'w').write(t)
    try: return json.loads(t)
    except ValueError: return t
def check(f,i,ans):
    rec=json.loads(open('folio%d.json'%f).read())['cryptograms'][i]
    hs=[o['json']['answer_sha256'] for o in rec['observations'] if 'answer_sha256' in o['json']]
    ok=hashlib.sha256(ans.encode()).hexdigest() in hs if hs else None
    print('record',f,i,'sha ok' if ok else ('SHA MISMATCH' if ok is False else 'no sha'),repr(ans))
    if ok is not False:
        a=ans_all();l=a.get(str(f),[]);l+=[None]*(i+1-len(l));l[i]=ans;a[str(f)]=l;json.dump(a,open('ans.json','w'))
    return ok
def show(f,limit=700):
    j=folio(f)
    if isinstance(j,str): print(j); return
    print([k for k in j], 'folio',j.get('folio'))
    for i,r in enumerate(j['cryptograms']):
        print('=====',i,r['record']); print(r['specification'])
        for o in r['observations']:
            s=json.dumps(o['json'],separators=(',',':'))
            print('--',o['name'],list(o['json'].keys()),len(s)); print(s[:limit])
