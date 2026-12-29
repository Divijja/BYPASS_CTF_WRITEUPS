import cv2,numpy as np,sys,os
cap=cv2.VideoCapture(sys.argv[1]);out=sys.argv[2]
print(cap.get(cv2.CAP_PROP_FPS),cap.get(cv2.CAP_PROP_FRAME_COUNT),cap.get(3),cap.get(4))
i=0;prev=None;thumbs=[];segs=[]
while True:
    r,f=cap.read()
    if not r: break
    np.save if False else None
    cv2.imwrite(f"{out}/{i:04d}.png",f)
    s=cv2.resize(f,(160,90)).astype(int)
    d=0 if prev is None else np.abs(s-prev).mean()
    if prev is None or d>6: segs.append((i,round(float(d),1)))
    prev=s
    if i%10==0:
        t=cv2.resize(f,(320,180));cv2.putText(t,str(i),(5,20),0,0.6,(0,255,255),2);thumbs.append(t)
    i+=1
print(i,len(segs),segs[:200])
while len(thumbs)%5: thumbs.append(np.zeros_like(thumbs[0]))
for k in range(0,len(thumbs),40):
    cv2.imwrite(f"{out}/../sheet{k//40}.png",np.vstack([np.hstack(thumbs[j:j+5]) for j in range(k,min(k+40,len(thumbs)),5)]))
