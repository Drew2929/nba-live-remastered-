"""The last four front end files with the EA sign: the loading screen's and the highlights' spinning sign (44 pictures each), "ON" in the highlights' frame,
their title pictures, the loading picture after a game, the career highlights. noea_last.py LIVE_ESPN_GNF INDIR OUTDIR (o_<name>.big: the game's own)"""
import sys,os,struct; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/../nba14_assets']
import numpy as np, feb, dds, gnf
from PIL import Image
def ddsraw(im):
    a=np.asarray(im.convert('RGBA')); H,W=a.shape[:2]
    return struct.pack('<8I',542327876,124,4111,H,W,W*4,0,0)+bytes(44)+struct.pack('<13I',32,0x41,0,32,0xff0000,0xff00,0xff,0xff000000,0x1000,0,0,0,0)+a[:,:,[2,1,0,3]].tobytes()
E=ddsraw(Image.new('RGBA',(4,4),(0,0,0,0)))
def main(live,I,O):
    T=Image.fromarray(np.asarray(gnf.load(open(live,'rb').read())[0]).astype('u1')[...,:3]).convert('RGBA'); os.makedirs(O,exist_ok=True)
    def go(n,new):
        d=open(f'{I}/o_{n}','rb').read(); f=feb.files(d); assert all(k in f for k in new),n
        for k,v in new.items():
            if not isinstance(v,bytes): assert v.size==dds.dds(f[k])[:2],(n,k,v.size)
        r=feb.pack(d,{k:v if isinstance(v,bytes) else ddsraw(v) for k,v in new.items()}); g=feb.files(r); assert list(g)==list(f) and all(g[k]==f[k] for k in f if k not in new); open(f'{O}/{n}','wb').write(r); print(n,len(new),'pictures',len(r)); return f
    L,R=T.crop((0,0,1024,1024)),T.crop((1024,0,2048,1024)); dark=lambda w,h: Image.new('RGBA',(w,h),(0,0,0,255))
    go('loading.big',{f'{k}.texture':E for k in range(3,90,2)})
    f=feb.files(open(f'{I}/o_postgamehighlights.big','rb').read()); a=dds.load(f['7.texture'])[0].astype('f4').copy(); x0,x1,y0,y1=326,386,72,124 # "ON": the boards behind it run level, from edge to edge
    t=np.linspace(0,1,x1-x0)[None,:,None]; l=a[y0:y1,x0-3:x0].mean(1)[:,None]; r=a[y0:y1,x1:x1+4].mean(1)[:,None]; a[y0:y1,x0:x1]=l*(1-t)+r*t
    fr=Image.fromarray(np.clip(a,0,255).astype('u1'),'RGBA')
    go('postgamehighlights.big',{**{f'{k}.texture':E for k in range(21,108,2)},'7.texture':fr,'113.texture':L,'112.texture':R})
    go('loadingpostgame.big',{'5.texture':L,'4.texture':R,'2.texture':dark(1024,64),'3.texture':dark(1024,64)})
    C=dark(544,384); C.paste(T.crop((0,0,1920,1024)).resize((544,290),Image.LANCZOS),(0,24)); go('careerhighlights.big',{'48.texture':C.crop((0,0,512,256)),'47.texture':C.crop((512,0,544,256)),'46.texture':C.crop((0,256,512,384)),'45.texture':C.crop((512,256,544,384))}); return fr
if __name__=='__main__': main(*sys.argv[1:4]).crop((0,0,900,220)).save('/tmp/frame.png')
