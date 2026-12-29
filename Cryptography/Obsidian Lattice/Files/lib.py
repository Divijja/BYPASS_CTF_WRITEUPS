import zlib,hashlib,json,base64,struct,itertools,random
D=json.load(open(r'Obsidian_Lattice.json'))
E=D['archive']['entries']
def dec(n,prev):
    x=bytes.fromhex(E[n-1])
    pt=bytes(a^b for a,b in zip(x,hashlib.shake_256(b'OL'+n.to_bytes(4,'big')+prev).digest(len(x))))
    return json.loads(zlib.decompress(pt))
def obs(c): return {o['name']:o.get('json',o.get('base64',o)) for o in c['observations']}
