import ast,base64,zlib,itertools
import numpy as np
def L(v): return ast.literal_eval(v) if isinstance(v,str) else v
def orchard(j):
    o={x['name']:x for x in j['observations']};card=o['plate-card.json']['json'];cols=L(card['fiducial_bgr'])
    def bmp(n):
        b=base64.b64decode(o[n]['base64']);w=int.from_bytes(b[18:22],'little',signed=True);h=int.from_bytes(b[22:26],'little',signed=True)
        off=int.from_bytes(b[10:14],'little');a=np.frombuffer(b[off:],np.uint8).reshape(abs(h),(w*3+3)//4*4)[:,:w*3].reshape(abs(h),w,3)
        return a if h<0 else a[::-1]
    frames=[]
    for k in range(4):
        ref=bmp(f'plate-{k}-reference.bmp');ex=bmp(f'plate-{k}-exposed.bmp')
        pts=[[(int(x),int(y)) for y,x in np.argwhere((ref==c).all(2))] for c in cols]
        H,W=ref.shape[:2];found=set()
        for p0,p1,p2 in itertools.product(*pts):
            u=(p1[0]-p0[0],p1[1]-p0[1]);v=(p2[0]-p0[0],p2[1]-p0[1])
            if u[0]*v[0]+u[1]*v[1] or abs(u[0])+abs(u[1])!=abs(v[0])+abs(v[1]) or u[0]*u[1] or v[0]*v[1] or not any(u): continue
            cell=lambda x,y:(p0[0]+x*u[0]+y*v[0],p0[1]+x*u[1]+y*v[1])
            if not all(0<=a<W and 0<=b<H for a,b in (cell(0,0),cell(15,0),cell(0,15),cell(15,15))): continue
            for c in range(3):
                bits=[]
                for y in range(1,16):
                    for x in range(1,16):
                        px,py=cell(x,y);ch=(x+2*y+c)%3
                        bits.append((int(ex[py,px,ch])^int(ref[py,px,ch]))&1)
                by=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,208,8))
                if zlib.crc32(by[:22])==int.from_bytes(by[22:],'big') and by[1]==20: found.add((by[0],by[2:22]))
        frames+=found;print('plate',k,len(found))
    parts=[[m for i,m in frames if i==q] for q in range(3)]
    for c in itertools.product(*parts):
        s=b''.join(c)
        if zlib.crc32(s)==int(card['combined_crc32']): return s.decode()
    raise Exception(frames)
SOLVERS={'Glass Orchard: False Plates':orchard}
