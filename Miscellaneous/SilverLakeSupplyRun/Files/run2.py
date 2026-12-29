import json,hashlib,struct,zlib,base64,sys
exec(open('s2.py').read())
exec(open('stage2.py').read().split("ct=base64")[0])
prev=disp
for seq in range(1,20):
    num,data=L[seq].split('|',1);assert int(num)==seq
    ct=base64.b85decode(data)
    ks=hashlib.shake_256(b'WS'+struct.pack('>I',seq)+prev.encode()).digest(len(ct))
    try: pt=zlib.decompress(bytes(x^y for x,y in zip(ct,ks))).decode()
    except Exception as e: print("FAIL at record",seq,e);break
    if seq==19: print('FLAGPAGE',pt);break
    rec=json.loads(pt);open(f'rec{seq}.json','w').write(pt)
    ans=[]
    for c in rec["cases"]:
        if c["record"] not in S: break
        a=S[c["record"]]({o["name"]:o.get("json",o) for o in c["observations"]});print(seq,c["record"],a[:100],flush=True);ans.append(a)
    if len(ans)<len(rec["cases"]):
        print("NEED record",seq,[c["record"] for c in rec["cases"] if c["record"] not in S]);break
    prev="\n".join(ans)
else:
    out=base64.b85decode(L[20].split('|',1)[1]) if len(L)>20 and L[20] else None
    open('final_answers.txt','w').write(prev)
