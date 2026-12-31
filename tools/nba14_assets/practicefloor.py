"""the practice floor (LIVE 14 calls it Tutorial): the EA circle and baseline name become NBA LIVE 27, from Drew's menu picture"""
import sys,os,numpy as np; sys.path[:0]=['/home/claude/l19',os.path.dirname(os.path.abspath(__file__))]
import gnf; from uniform import pic7; from PIL import Image
P,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); W=Image.open('/home/claude/fe/art/wordmark.png'); W=W.crop(W.getbbox())
def fit(w,h): s=min(w/W.width,h/W.height); return W.resize((round(W.width*s),round(W.height*s)),Image.LANCZOS)
def save(n,a):
    d=pic7(a); b=np.asarray(gnf.load(d)[0]).astype(int); e=abs(b-a); assert e[...,3].mean()<3 and e[a[...,3]>200][:,:3].mean()<5,(n,e.mean()); open(O+'/'+n,'wb').write(d); return Image.fromarray(b.astype('u1'))
a=np.asarray(gnf.load(P+'/tutorial_court_center_logo.gnf')[0]).copy(); y,x=np.mgrid[:1024,:1024]; r=np.hypot(x-511.5,y-511.5)
disc=(r<336)&(a[...,:3].max(-1)<60)|(r<328); a[disc,:3]=(14,16,22)            # the black disc without EA's letters; the rings cut into it stay
t=fit(600,300); q=Image.fromarray(a[...,:3]); q.paste(t,(round(512-t.width/2),round(512-t.height/2)),t); a[...,:3]=np.asarray(q); c=save('tutorial_court_center_logo.gnf',a)
t=fit(500,116); e=np.zeros((128,512,4),'u1'); q=Image.new('RGBA',(512,128),(230,238,248,0)); q.paste(t,(round(256-t.width/2),round(64-t.height/2)),t)
e=np.asarray(q).copy(); o=e[...,3]<8; e[o,:3]=(200,215,235); e=save('tutorial_court_end_logo.gnf',e)
S=Image.new('RGB',(1100,760),(196,140,84)); S.paste(c.resize((700,700)),(0,30),c.resize((700,700))); S.paste(Image.new('RGB',(380,140),(20,20,20)),(710,200)); S.paste(e.resize((370,92)),(715,224),e.resize((370,92))); S.save('/tmp/w.png'); print(W.size)
