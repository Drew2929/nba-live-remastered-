"""NBA LIVE 27 from Drew's menu picture, cut out: wordmark() -> RGBA, without the line under it"""
import sys; sys.path[:0]=['/home/claude/fe','/home/claude/fe/art']
import numpy as np, importlib.util
from PIL import Image
from scipy.ndimage import label,binary_fill_holes,gaussian_filter as G,binary_opening
def wordmark():
    sp=importlib.util.spec_from_file_location('mb','/home/claude/fe/art/menubg.py'); mb=importlib.util.module_from_spec(sp); sp.loader.exec_module(mb)
    k=2; b=np.asarray(mb.menubg(3344,1882)).astype('f4')[int(192*k):int(332*k),int(118*k):int(1140*k)]
    v=b.max(-1); sat=v-b.min(-1); m=(v>112)|((b[...,2]>95)&(b[...,2]>b[...,0]+45))
    m[:, :40]&=v[:, :40]>150; m=binary_opening(m,iterations=2); L,n=label(m); s=np.bincount(L.ravel()); ok=np.zeros(n+1,bool)
    for i in range(1,n+1):
        y,x=np.nonzero(L==i); ok[i]=s[i]>2500 and y.max()-y.min()>120
    m=ok[L]; al=np.clip(G(m.astype('f4'),1.1)*1.6-.3,0,1); return Image.fromarray(np.dstack([np.clip(b,0,255),al*255]).astype('u1'),'RGBA')
if __name__=='__main__':
    w=wordmark(); w=w.crop(w.getbbox()); w.save('/home/claude/fe/art/wordmark.png'); print(w.size); S=Image.new('RGB',w.size,(12,16,26)); S.paste(w,(0,0),w); T=Image.new('RGB',(w.width,2*w.height),(120,120,120)); T.paste(S); T.paste(w,(0,w.height),w); T.save('/tmp/w.png')
