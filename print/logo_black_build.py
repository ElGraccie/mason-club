# Mason Club wordmark from the owner's clean black-on-white file -> SVG path (black) without background
import numpy as np,cv2,sys
from PIL import Image
src=sys.argv[1] if len(sys.argv)>1 else '/tmp/wl/logo2/src.png'
im=Image.open(src).convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im)
L=np.array(bg.convert('L')).astype(np.float32)/255
ink=1-L
S=3
big=cv2.resize(ink,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
big=cv2.GaussianBlur(big,(0,0),1.6)
m=(big>.5).astype(np.uint8)*255
m=cv2.morphologyEx(m,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
ys,xs=np.where(m>0);m=m[ys.min():ys.max()+1,xs.min():xs.max()+1];H,W=m.shape
cs,_=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
d=[]
for c in cs:
    if cv2.contourArea(c)<200:continue
    c=cv2.approxPolyDP(c,1.0,True)[:,0,:]
    d.append('M'+' '.join(f'{x} {y}' for x,y in c)+'Z')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><path fill="#000" fill-rule="evenodd" d="{"".join(d)}"/></svg>'
open('/tmp/wl/logo2/logo_black.svg','w').write(svg);print(W,H,len(svg)//1024,'KB',len(d))
