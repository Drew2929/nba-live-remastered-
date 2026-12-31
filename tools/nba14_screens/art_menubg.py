from PIL import Image, ImageFilter
import numpy as np, cv2
from scipy.ndimage import gaussian_filter
def menubg(W=3840,H=2160,logo=True):
    a=np.asarray(Image.open('/home/claude/ref/menu.png').convert('RGB')).astype('f4'); h,w=a.shape[:2]
    # words, badge and button bar out
    m=np.zeros((h,w),'u1'); v0=a.max(-1); t=(cv2.dilate(((v0>70)).astype('u1'),np.ones((13,13),'u1'))); m[400:800,60:700]=t[400:800,60:700]; m[405:510,90:720]=1; m[846:,0:320]=1; m[14:196,300:530]=1
    if not logo: m[186:402,60:1180]=1
    s=cv2.resize(a.astype('u1'),(w//4,h//4),interpolation=cv2.INTER_AREA); ms=cv2.resize(m,(w//4,h//4),interpolation=cv2.INTER_NEAREST); s=cv2.inpaint(s,ms,7,cv2.INPAINT_TELEA); s=cv2.GaussianBlur(s,(0,0),4)
    s=cv2.resize(s,(w,h),interpolation=cv2.INTER_CUBIC).astype('f4'); k=cv2.GaussianBlur(cv2.dilate(m,np.ones((9,9),'u1')).astype('f4'),(0,0),7)[...,None]; b=a*(1-k)+s*k
    # red light becomes icy blue; the league's own marks keep their colours
    keep=np.zeros((h,w),'f4')
    for poly in([(146,195),(213,195),(213,332),(146,332)],[(840,92),(934,92),(934,210),(840,210)],[(795,8),(835,8),(835,66),(795,66)],[(1405,200),(1500,190),(1655,205),(1600,660),(1375,625)],[(495,770),(700,690),(1142,700),(1070,812),(600,790)]): cv2.fillPoly(keep,[np.array(poly,'i4')],1.)
    keep=cv2.GaussianBlur(keep,(0,0),3)
    if not logo: dk=cv2.GaussianBlur((m*1.).astype('f4'),(0,0),30)[...,None]*.6; dk[402:]*=np.linspace(1,0,h-402)[:,None,None]; b=b*(1-dk)
    r,g,bl=b[...,0],b[...,1],b[...,2]; red=np.clip((r-np.maximum(g,bl)*1.05)/28,0,1)*(1-keep); v=b.max(-1); n=b.min(-1)
    ice=np.stack([n*.75+v*.10,n*.55+v*.50,n*.1+v*1.02],-1); o=b*(1-red[...,None])+ice*red[...,None]
    o=cv2.resize(o,(W,int(round(h*W/w))),interpolation=cv2.INTER_CUBIC); y=max(0,(o.shape[0]-H)//2); o=o[y:y+H]
    # a soft dark field under the list
    X=np.linspace(0,1,W)[None,:]; Y=np.linspace(0,1,H)[:,None]; d=np.clip(1-X/.46,0,1)**.7*np.clip((Y-.36)/.08,0,1); o=o*(1-.55*d[...,None])
    return Image.fromarray(np.clip(o,0,255).astype('u1'))
if __name__=='__main__': i=menubg(logo=False); i.resize((1280,720),Image.LANCZOS).save('mb.jpg',quality=88)
