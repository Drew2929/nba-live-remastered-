"""the last EA signs in shows and pop-ups: NBA LIVE 27 instead, or nothing"""
import sys; sys.path[:0]=['/home/claude/fe','/home/claude/fe/art']
from menu import *; from dds import load
from PIL import Image; import numpy as np
M=Image.open('/home/claude/fe/art/wordmark.png')
def plate(w,h,cy=.5,fill=.82,used=None,glow=1.):
    uh=used or h; Y,X=np.mgrid[0:h,0:w].astype('f4'); u=(X-w/2)/w; v=(Y-uh*cy)/uh; hor=uh*(cy+.24)
    a=np.zeros((h,w,3),'f4')+np.array([7,10,18]); a+=np.array([14,40,92])*(np.exp(-(u*2.1)**2-(v*2.4)**2)*glow)[...,None]
    l=np.exp(-((Y-hor)/(.012*uh+.8))**2)*np.clip(1-(2.1*u)**2,0,1)**1.5; a+=np.array([70,150,255])*(l*.9*glow)[...,None]; a+=np.array([20,60,130])*(np.exp(-((Y-hor)/(.07*uh))**2)*np.clip(1-(2.1*u)**2,0,1)*.6*glow)[...,None]
    im=Image.fromarray(np.clip(a,0,255).astype('u1')).convert('RGBA'); s=min(w*fill/M.width,uh*.62/M.height); t=M.resize((round(M.width*s),round(M.height*s)),Image.LANCZOS); im.paste(t,(round((w-t.width)/2),round(uh*cy-t.height*.56)),t); return im
E=ddsraw(Image.new('RGBA',(4,4),(0,0,0,0)))
def ch(n,T): d=best(n); q=files(d); assert all(k in q for k in T),n; save(n,pack(d,{k:(v if isinstance(v,bytes) else ddsraw(v)) for k,v in T.items()}))
S=[]
def P(im): S.append(im); return im
def pic(n,k): return Image.fromarray(load(files(best(n))[k])[0].copy(),'RGBA')
if __name__=='__main__':
    ch('nba/screen/decal/franchisetext.big',{'2.texture':P(plate(512,256))})
    n='nba/screen/decal/halftime.big'; o=pic(n,'2.texture'); a=np.asarray(o); used=int(np.nonzero(a[...,3].max(1)>8)[0].max())+1; p=plate(512,128,used=used,glow=.7); p.putalpha(o.getchannel('A')); ch(n,{'2.texture':P(p)}); print('used',used)
    ch('nba/screen/ingame/bannerswatermark/watermark.big',{'2.texture':E})
    n='nba/screen/popup/shootaround.big'; o=pic(n,'39.texture'); a=np.asarray(o)[...,:3].max(-1); used=int(np.nonzero(a.max(1)>12)[0].max())+1; print('used',used,o.size); c=mb.menubg(3840,2160).convert('RGB'); r=1024/used; cw=min(3840,int(2160*r)); chh=int(cw/r); q=c.crop((0,(2160-chh)//2,cw,(2160-chh)//2+chh)).resize((1024,used),Image.LANCZOS); T=Image.new('RGBA',(1024,512),(0,0,0,255)); T.paste(q,(0,0)); ch(n,{'39.texture':P(T)})
    n='nba/screen/media/eatrax.big'; ch(n,{'23.texture':P(plate(512,512,.5))})
    n='nba/screen/frontend/careerhighlights.big'
    for k in ('46.texture','48.texture'): P(pic(n,k))
    x=y=0; Z=Image.new('RGB',(1560,1100),(90,90,110))
    for im in S:
        if x+im.width>1560: x=0; y+=520
        Z.paste(im,(x,y),im); x+=im.width+8
    Z.save('/tmp/w.png')
