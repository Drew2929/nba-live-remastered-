"""the NBA LIVE title picture without the EA sign: ESPN alone, in the middle"""
import sys,numpy as np; sys.path[:0]=['/home/claude/l19']
from scipy.ndimage import gaussian_filter as G,binary_dilation as D,binary_fill_holes as F
from PIL import Image
a=np.load('/home/claude/espn/live.npy').astype('f4'); o=a.copy(); y0,y1=560,790; X=a[y0:y1,:,:3]
r,g,b=X[...,0],X[...,1],X[...,2]; H,W=r.shape; m=np.zeros((H,W),bool); m[:,600:1040]=(r>g+45)[:,600:1040]; m[:110,600:1040][:]=m[:110,600:1040]
m[:20]=0; e=D(m,iterations=5); e[:, :600]=0; from scipy.ndimage import label
e=F(e); mask=e.copy(); mask[60:145-3+3,1040:1130]=1; yy,xx=np.mgrid[:H,:W]; mask|=(xx-(560+680))**2+(yy-(520+157-y0))**2<101**2
mask=D(mask,iterations=4)
w=(~mask).astype('f4'); S=(14,60); low=np.stack([G(X[...,c]*w,S)/np.maximum(G(w,S),1e-4) for c in range(3)],-1)
# grain from beside: the left from further left, the right from further right, mirrored
src=np.where(xx<1040,np.clip(2*600-xx-12,0,W-1),np.clip(2*1350-xx,0,W-1)); C=X[yy,src]; Cl=np.stack([G(C[...,c],(6,20)) for c in range(3)],-1); fill=low+(C-Cl)
soft=G(mask.astype('f4'),2)[...,None]; soft=np.maximum(soft,mask[...,None]); plate=X*(1-soft)+fill*soft
em=G(D(m,iterations=3).astype('f4'),1.0)[...,None]; ys,xs=np.nonzero(m); cx=(xs.min()+xs.max())//2; mid=int(sys.argv[1]) if len(sys.argv)>1 else 950; s=mid-cx; print('espn',xs.min(),xs.max(),'moves',s)
Es,Em=np.roll(X,s,1),np.roll(em,s,1); o[y0:y1,:,:3]=plate*(1-Em)+Es*Em
np.save('live2.npy',o); Image.fromarray(np.clip(o[...,:3],0,255).astype('u1')).save('/tmp/w.png')
