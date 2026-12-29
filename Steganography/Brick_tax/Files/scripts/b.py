from PIL import Image
import numpy as np,sys
Image.MAX_IMAGE_PIXELS=None
a=np.array(Image.open(sys.argv[1])).astype(int)
o=sys.argv[2]
for c in range(3):
    Image.fromarray(((a[...,c]&1)*255).astype(np.uint8)).save(f'{o}/lsb{c}.png')
def stretch(x): return np.clip(128+x*12,0,255).astype(np.uint8)
Image.fromarray(stretch(a[...,0]-a[...,1])).save(o+'/rg.png')
Image.fromarray(stretch(a[...,2]-a[...,1])).save(o+'/bg.png')
for d,n in ((a[...,0]-a[...,1],'rg'),(a[...,2]-a[...,1],'bg')):
    v,c=np.unique(d,return_counts=True); print(n,[(int(x),int(y)) for x,y in zip(v,c) if y>500])
print(a[:4,:8].tolist())
F=np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(a.mean(2)))))
Image.fromarray((255*F/np.percentile(F,99.99)).clip(0,255).astype(np.uint8)).save(o+'/fft.png')
