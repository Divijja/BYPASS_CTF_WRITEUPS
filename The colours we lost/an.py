import sys
from PIL import Image, ImageChops
p=sys.argv[1]
im=Image.open(p); print(im.format, im.mode, im.size, {k:str(v)[:200] for k,v in im.info.items()})
rgb=im.convert('RGB'); r,g,b=rgb.split()
for n,x,y in (('rg',r,g),('gb',g,b),('rb',r,b)):
    d=ImageChops.difference(x,y); print(n,d.getextrema(),d.point(lambda v:255 if v else 0).getbbox(), sum(d.histogram()[1:]))
for n,c in zip('RGB',(r,g,b)):
    c.point(lambda v:(v&1)*255).save('lsb_%s.png'%n)
# chroma amplified
med=ImageChops.add(ImageChops.add(r,g,3),b,3)
for n,c in zip('RGB',(r,g,b)):
    others=[x for x in (r,g,b) if x is not c]
    avg=ImageChops.add(others[0],others[1],2)
    ImageChops.subtract(c,avg).point(lambda v:min(255,v*40)).save('ch_%s.png'%n)
d=open(p,'rb').read()
print(len(d), d[-200:])
