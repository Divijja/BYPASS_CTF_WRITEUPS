import json,sys
def parts(p):
    assert p[:4]==b'NRC4'
    i=4;out=[]
    while i<len(p):
        n=int.from_bytes(p[i:i+4],'little');out.append(json.loads(p[i+4:i+4+n]));i+=4+n
    return out
if __name__=='__main__':
    for j in parts(open(sys.argv[1],'rb').read()):
        print('#####',j.get('record'));print(j.get('specification'));print(list(j.keys()))
        for o in j.get('observations',[]):
            s=json.dumps(o.get('json',o));print('--',o.get('name'),len(s),s[:700])
