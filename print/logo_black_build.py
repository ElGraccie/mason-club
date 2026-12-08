# clean black MASON CLUB wordmark: smooth the rough cut-out edges, finish the clipped N and M, trace to SVG
import numpy as np,cv2
from PIL import Image
S=4
A=np.array(Image.open('/home/claude/mason-club/assets/logo.webp').convert('RGBA'))[:,:,3].astype(np.float32)/255
h,w=A.shape
# finish the edges cut by the image border, following the slant of each letter
P=24;B=np.zeros((h,w+2*P),np.float32);B[:,P:P+w]=A
rows=[y for y in range(h) if A[y,w-1]>.5]
if rows:
    y1=max(rows)  # lowest row still cut; the edge below it is the real one, slope 0.22 px per row
    for y in rows:
        ext=int(round(.22*(y1-y)));B[y,P+w:P+w+ext]=1
rows=[y for y in range(h) if A[y,0]>.5]
if rows:
    y0=min(rows)
    for y in rows:
        ext=int(round(.56*(y-y0)));B[y,P-ext:P]=1
big=cv2.resize(B,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
big=cv2.GaussianBlur(big,(0,0),8.5)
m=(big>.5).astype(np.uint8)*255
m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
ys,xs=np.where(m>0);x0,x1,y0_,y1_=xs.min(),xs.max(),ys.min(),ys.max()
m=m[y0_:y1_+1,x0:x1+1];H,W=m.shape
cs,hi=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
d=[]
for c in cs:
    if cv2.contourArea(c)<40:continue
    c=cv2.approxPolyDP(c,1.6,True)[:,0,:]
    d.append('M'+' '.join(f'{x},{y}' for x,y in c)+'Z')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><path fill="#000" fill-rule="evenodd" d="{"".join(d)}"/></svg>'
open('/tmp/wl/logo/logo_black.svg','w').write(svg)
Image.fromarray(255-m).save('/tmp/wl/logo/mask.png')
print(W,H,len(svg)//1024,'KB',len(d),'paths')
