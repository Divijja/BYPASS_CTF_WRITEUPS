from PIL import Image
import numpy as np,sys
a=np.array(Image.open(sys.argv[1])).astype(int)[::6,::6]
p=(a[...,0]-a[...,1]+6)//2; q=(a[...,2]-a[...,1]+6)//2
np.savez('../g.npz',p=p,q=q,g=a[...,1])
for n,d in (('p',p),('q',q)):
    ys,xs=np.where((d<0)|(d>3)); print(n,[(int(x),int(y),int(d[y,x])) for y,x in zip(ys,xs)])
def sv(n,x,m): Image.fromarray((x*255//m).astype(np.uint8)).resize((1059,1059),0).save('../'+n+'.png')
pp=p%4; qq=q%4
sv('planes',np.block([[pp&1,pp>>1],[qq&1,qq>>1]]),1)
sv('xor',np.block([[pp^qq,(pp+qq)%4],[(pp-qq)%4,pp]]),3)
for n,d in (('p',pp),('q',qq)):
    print(n,np.bincount(d.ravel()),'horiz eq',(d[:,1:]==d[:,:-1]).mean(),'vert eq',(d[1:]==d[:-1]).mean())
print('p==q',(pp==qq).mean())
