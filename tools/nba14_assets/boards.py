"""The 2018-19 boards and stanchion pads -> loose/ (fit.py first)"""
import sys,os,numpy as np; sys.path[:0]=['/home/claude/l19']; import gnf; from uniform import pic7; from PIL import Image
def ld(p): return np.clip(np.asarray(gnf.load(open(p,'rb').read())[0]),0,255).astype('f4')
O=sys.argv[1]; os.makedirs(O,exist_ok=True); S=[]
def put(n,a): r=pic7(a); open(f'{O}/{n}','wb').write(r); b=np.asarray(gnf.load(r)[0]).astype('f4'); print(n,a.shape,'error %.2f'%abs(b-a).mean()); S.append((n,a))
def new(n): return np.load(f'out/{n}.npy').astype('f4')
for n in ('adboards_atlantahawks','adboards_clippers','adboards_philadelphiasixers','bobcats_adboards','golden_adboards_players','nuggets_adboard_design','nuggets_adboards_denvernuggets','timberwolves_adboards','raptors_stanchion_arm_decals'): put(n+'.gnf',new(n+'.gnf'))
a,b=ld('ads/bucks_adboards_milwaukeebucks.gnf'),new('bucks_adboards_milwaukeebucks.gnf') # only the cells with the new marks: the others hold HOME / GUESTS and a red block
for y0,y1,x0,x1 in((0,128,0,1024),(512,768,0,512),(853,1024,853,1024)): a[y0:y1,x0:x1]=b[y0:y1,x0:x1]
put('bucks_adboards_milwaukeebucks.gnf',a)
a,b=ld('ads/toronto_adboards_torontoraptors.gnf'),new('toronto_adboards_torontoraptors.gnf'); b[768:]=a[768:]; put('toronto_adboards_torontoraptors.gnf',b)
a,b=ld('ads/pistons_adboards_detroitpistons.gnf'),new('pistons_adboards_detroitpistons.gnf'); b[384:512]=a[384:512]; put('pistons_adboards_detroitpistons.gnf',b)
for n,c in dict(bucks=(55,77,63),clippers=(194,16,30),hawks=(35,31,32),bobcats=(46,45,87),philadelphia=(27,50,140),portland=(178,37,49),toronto=(49,50,49)).items():
    a=ld(f'ads/{n}_stanchion_padding.gnf'); H,W=a.shape[:2]; m=np.median(a[H*5//8:H*7//8,W//8:W*5//8,:3].reshape(-1,3),0); w=np.clip(1.6-np.abs(a[...,:3]-m).max(-1)/22,0,1); w[:,int(W*.74):][H//2:]=0; w[:H//2-H//40,:W//2]=0
    t=np.clip((np.array(c)-31)*1.14,8,255); o=a.copy(); o[...,:3]=np.clip(a[...,:3]*(1-w[...,None])+(a[...,:3]-m+t)*w[...,None],0,255); put(f'{n}_stanchion_padding.gnf',o)
W=Image.new('RGB',(1500,250*((len(S)+5)//6)))
for i,(n,a) in enumerate(S): W.paste(Image.fromarray(a[...,:3].astype('u1')).resize((245,245)),(i%6*250,i//6*250))
W.save('/tmp/w.png')
