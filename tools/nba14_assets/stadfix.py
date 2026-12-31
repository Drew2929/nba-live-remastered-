import sys,os,re; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']
import numpy as np, get, gnf; from outfit import *; from uniform import pic7; from PIL import Image; from scipy.ndimage import gaussian_filter as G
S14=get.index('l14.tsv',r'gameexplorer/stadium_(\w+)_bigfile\.big$'); O='season18/loose/'; I=get.index('l19.tsv',r'gameexplorer/([\w\-\. ]+\.gnf)$'); ld=lambda b: np.clip(np.asarray(gnf.load(b)[0]),0,255).astype('f4')
def part(t,k):
    b=get.read(get.G14,S14[t][0]); return [ld(unchunk(b[o:o+s])) for n,o,s in entries(b) if n.lower()==k][0]
for t,k,(x0,x1,y0,y1) in(('denver_nuggets','nuggets_banners_tp.gnf',(.50,.70,.5,1)),('phoenix_suns','suns_jumbotron_tp.gnf',(.62,.685,0,1))):
    a=part(t,k); b=ld(unchunk(get.read(get.G19,max(I[k],key=lambda e:get.R19.get(e[0],-1))))); b[...,:3]=np.clip(b[...,:3]*1.14-35,0,255); h,w=a.shape[:2]; s=np.s_[int(y0*h):int(y1*h),int(x0*w):int(x1*w)]; b[s]=a[s]; open(O+k,'wb').write(pic7(b)); Image.fromarray(np.hstack([a,b])[...,:3].astype('u1')).resize((1000,500)).save('s/f_'+k[:4]+'.jpg')
a=part('charlotte_bobcats','bobcats_banner.gnf'); h,w=a.shape[:2]; c=ld(open(O+'bobcats_adboards.gnf','rb').read())[512+20:768-20,30:482,:3]
sh=a[...,:3].min(-1); paper=(a[...,:3].max(-1)-sh<45)&(sh>120); f=G(np.where(paper,sh,0),(6,6))/np.maximum(G(paper.astype('f4'),(6,6)),1e-3); f=np.where(G(paper.astype('f4'),6)<.02,205,f); f=f/np.percentile(f,80)
ys,xs=np.nonzero(paper); y0,y1,x0,x1=np.percentile(ys,.5),np.percentile(ys,99.5),np.percentile(xs,.5),np.percentile(xs,99.5); y0,y1,x0,x1=map(int,(y0,y1,x0,x1)); r=a.copy()
q=np.asarray(Image.fromarray(c.astype('u1')).resize((x1-x0,y1-y0),3)).astype('f4'); r[y0:y1,x0:x1,:3]=np.clip(q*np.clip(f[y0:y1,x0:x1,None],.4,1.15),0,255); open(O+'bobcats_banner.gnf','wb').write(pic7(r)); Image.fromarray(np.hstack([a,r])[...,:3].astype('u1')).resize((1000,500)).save('s/f_bobc.jpg'); print(a.shape,(x0,x1,y0,y1))
