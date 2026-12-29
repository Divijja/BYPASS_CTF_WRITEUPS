import numpy as np
from PIL import Image
z=np.load('../g.npz'); P=z['p']%4; Q=z['q']%4; N=353
Y,X=np.mgrid[0:N,0:N]
pa,pb=(5,68),(347,68); qa,qb=(73,301),(279,199)
inv=pow(pb[0]-pa[0],-1,N); b,d=19,303
ux=X-pa[0]; uy=Y-pa[1]
m00=(qb[0]-qa[0])*inv%N; m10=(qb[1]-qa[1])*inv%N
nx=(m00*ux+b*uy+qa[0])%N; ny=(m10*ux+d*uy+qa[1])%N
W=Q[ny,nx]
print('M',m00,b,m10,d,'c',(qa[0]-m00*pa[0]-b*pa[1])%N,(qa[1]-m10*pa[0]-d*pa[1])%N)
J=np.bincount((P*4+W).ravel(),minlength=16).reshape(4,4); print(J)
np.save('../w.npy',W)
tiles=[(P-W)%4,(P+W)%4,P^W,(W-P)%4]
img=np.block([[tiles[0],tiles[1]],[tiles[2],tiles[3]]])
Image.fromarray((img*85).astype(np.uint8)).resize((1412,1412),0).save('../comb.png')
