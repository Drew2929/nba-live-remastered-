from PIL import Image, ImageFilter
import numpy as np
from scipy.ndimage import gaussian_filter
c=Image.open('/home/claude/ref/cover.png').convert('RGB'); W,H=1920,1080
def title(W=1920,H=1080,x0=600):
    k=(W-x0)/c.width; im=c.resize((W-x0,int(c.height*k)),Image.LANCZOS); im=np.asarray(im).astype('f4')[:H]
    o=np.zeros((H,W,3),'f4'); o[:,x0:]=im
    # to the left the picture goes on as its own mirror image, softer and darker the further out
    import cv2
    q=np.asarray(c).copy(); mk=np.zeros(q.shape[:2],'u1'); mk[300:640,15:]=1; mk[40:330,165:460]=1; mk[600:640,:]=0; mk[860:,60:]=1; mk[700:900,120:]=1
    sm=cv2.resize(q,(q.shape[1]//4,q.shape[0]//4),interpolation=cv2.INTER_AREA); ms=cv2.resize(mk,sm.shape[1::-1],interpolation=cv2.INTER_NEAREST); sm=cv2.inpaint(sm,ms,9,cv2.INPAINT_TELEA)
    big=cv2.resize(sm,(W-x0,int(c.height*k)),interpolation=cv2.INTER_CUBIC).astype('f4')[:H]; mb=cv2.GaussianBlur(cv2.resize(mk.astype('f4'),(W-x0,int(c.height*k)))[:H],(0,0),8)[...,None]
    src=im*(1-mb)+big*mb
    m=src[:, :x0][:, ::-1]; out=np.zeros_like(m); y=np.arange(x0)[::-1]/x0 # 0 at the cover's edge, 1 at the far left
    lv=[gaussian_filter(m,(s,s,0)) for s in (6,24,60)]; t=np.clip(y*3,0,2); 
    for i in range(2): w=np.clip(1-abs(t-i),0,1)[None,:,None]; out+=lv[i]*w
    out+=lv[2]*np.clip(1-abs(t-2),0,1)[None,:,None]
    navy=np.array([6,12,26],'f4'); f=(np.clip(y,0,1)**.8)[None,:,None]; out=out*(1-.72*f)+navy*.72*f; o[:,:x0]=out
    # the seam: twelve pixels of the cover give way to the soft picture
    n=70; w=np.linspace(0,1,n)[None,:,None]; o[:,x0:x0+n]=gaussian_filter(o[:,x0-n:x0+2*n],(6,6,0))[:,n:2*n]*(1-w)+o[:,x0:x0+n]*w
    # floor of the picture a little darker, for the text
    v=np.clip((np.arange(H)-H*.8)/(H*.2),0,1)[:,None,None]; o*=1-.45*v
    return Image.fromarray(np.clip(o,0,255).astype('u1'))
if __name__=='__main__': t=title(); t.save('title.png'); t.resize((1200,675)).save('t.jpg',quality=88)
