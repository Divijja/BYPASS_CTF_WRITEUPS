from PIL import Image
import numpy as np,sys
a=np.array(Image.open(sys.argv[1])).astype(int)
for n,d in (('rg',a[...,0]-a[...,1]),('bg',a[...,2]-a[...,1])):
    v,c=np.unique(d,return_counts=True); print(n,list(zip(v.tolist(),c.tolist())))
    ys,xs=np.where(~np.isin(d,[-6,-4,-2,0])); print(len(ys),[(int(x),int(y),int(d[y,x]),a[y,x].tolist()) for y,x in zip(ys[:60],xs[:60])])
    for bs in (2,3,4,6):
        for off in range(bs):
            e=d[off:,off:]; h,w=(e.shape[0]//bs*bs,e.shape[1]//bs*bs); e=e[:h,:w].reshape(h//bs,bs,w//bs,bs)
            f=(e==e[:,:1,:,:1]).all(axis=(1,3)).mean()
            if f>0.3: print(n,'block',bs,'off',off,f)
