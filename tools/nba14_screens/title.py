"""Drew's cover as LIVE 14's title screen."""
import sys; sys.path[:0]=['/home/claude/fe','/home/claude/fe/art']
from bar import *; from PIL import ImageFont
import importlib.util
sp=importlib.util.spec_from_file_location('ta','/home/claude/fe/art/title.py'); ta=importlib.util.module_from_spec(sp); sp.loader.exec_module(ta)
def press(text='PRESS START',w=671*2,h=53*2):
    """The prompt: silver letters with a blue edge, twice the size of its place."""
    im=Image.new('L',(w,h),0); F=ImageFont.truetype('/home/claude/fe/font/bignoodletitlingoblique.ttf',92); d=ImageDraw.Draw(im); x=0
    tw=sum(d.textlength(ch,font=F)+9 for ch in text)-9; x=(w-tw)/2
    for ch in text: d.text((x,2),ch,font=F,fill=255); x+=d.textlength(ch,font=F)+9
    a=np.asarray(im).astype('f4')/255; ys=np.where(a.any(1))[0]; top,bot=ys[0],ys[-1]; t=np.clip((np.arange(h)-top)/(bot-top),0,1)[:,None]
    sil=np.where(t<.5,250-70*t,205+60*(t-.5)); glow=np.clip(gaussian_filter(a,9)*1.5,0,1); al=np.maximum(a,glow*.75); k=a[...,None]
    rgb=np.stack([sil*np.ones((1,w)),(sil+3)*np.ones((1,w)),(sil+8)*np.ones((1,w))],-1)*k+np.array([18,110,235.])*(1-k)
    return Image.fromarray(np.dstack([np.clip(rgb,0,255),al*255]).astype('u1'),'RGBA')
def build_title(d):
    q=files(d); a=Apt(q['0.default'],q['1.const']); D=a.d; new={}
    big=ta.title(3840,2160,1200).convert('RGBA') # twice the stage
    # four pictures: characters 4,3 above and 2,1 below, 1024 and 64 units high
    S=2; cut=lambda x,y,w,h: big.crop((x*S,y*S,min((x+w)*S,3840),min((y+h)*S,2160)))
    def tex(im,w,h): t=Image.new('RGBA',(w,h),(0,0,0,255)); t.paste(im,(0,0)); return t
    import etcpak
    def bc7(im):
        a_=np.asarray(im.convert('RGBA')); H,W_=a_.shape[:2]; p=etcpak.BC7CompressBlockParams(); 
        b=etcpak.compress_bc7(a_.tobytes(),W_,H,p); return struct.pack('<8I',542327876,124,659463,H,W_,W_*H,1,1)+bytes(44)+struct.pack('<13I',32,4,0x30315844,0,0,0,0,0,0x1000,0,0,0,0)+struct.pack('<5I',98,3,0,1,0)+b
    new['5.texture']=bc7(tex(cut(0,0,1024,1024),2048,2048)); new['4.texture']=bc7(tex(cut(1024,0,896,1024),2048,2048)); new['3.texture']=bc7(tex(cut(0,1024,1024,56),2048,128)); new['2.texture']=bc7(tex(cut(1024,1024,896,56),2048,128))
    m=lambda x,y:(S,0,0,S,-x*S,-y*S)
    new['6.default']=geo([(4,m(0,0),[(0,0,1024,1024)],W),(3,m(1024,0),[(1024,0,1920,1024)],W),(2,m(0,1024),[(0,1024,1024,1080)],W),(1,m(1024,1024),[(1024,1024,1920,1080)],W)])
    t=Image.new('RGBA',(2048,128),(0,0,0,0)); t.paste(press(),(0,0)); new['13.texture']=ddsraw(t); new['14.default']=geo([(12,(S,0,0,S,0,0),[(0,0,671,53)],W)])
    f=lambda o,*v: struct.pack_into(f'<{len(v)}f',D,o,*v); n=0
    for fr,o,k in a.controls(206):
        if k!=3: continue
        p=a.place(o); nm=p['name']
        if nm in('mcMovie','mcLogoSequence','mcFlare'): f(o+20,0.,0.,0.,0.); n+=1
        if nm=='mcPressStart': f(o+36,-70.,660.); n+=1
        if nm=='mcAutoSave': f(o+20,.62,0.,0.,.62,100.,985.); n+=1
        if nm=='mcCopyrightNotice': f(o+20,.8,0.,0.,.8,385.,1040.); n+=1
    assert n==6; new['0.default']=bytes(D); return pack(d,new)
if __name__=='__main__':
    p=press(); s=Image.new('RGB',p.size,(10,16,32)); s.paste(p,(0,0),p); s.save('/home/claude/fe/art/press.png')
    r=build_title(open('/home/claude/fe/raw/data_boot/nba/screen/splash/pressstartanims.big','rb').read()); os.makedirs('/home/claude/fe/out/nba/screen/splash',exist_ok=True); open('/home/claude/fe/out/nba/screen/splash/pressstartanims.big','wb').write(r); print(len(r))
