import sys,json;sys.path.append('.');import L
for k,(h,F) in enumerate(L.load(int(sys.argv[1]))):
    print('=== part',k,h.pop('record',None));print(h.pop('specification',None));print('extra',str(h)[:600])
    for n,b in F.items():
        try:
            j=json.loads(b)
            print(n,len(b),{k:str(v)[:150] for k,v in j.items()} if isinstance(j,dict) else str(j)[:400])
        except Exception:print(n,len(b),b[:200])
