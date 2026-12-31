"""the EA cells on the boards round the court become NBA LIVE 27 (from Drew's menu picture)"""
import sys,os,numpy as np; sys.path[:0]=['/home/claude/l19','/home/claude/danilenko22/nba-live-19-ps4-port-windows/tools/nba14_assets']
import gnf; from uniform import pic7; from PIL import Image
W=np.asarray(Image.open('/home/claude/fe/art/wordmark.png')).copy()
r,g,b=(W[:60,1480:1620,i].astype(int) for i in range(3)); bad=(r>g-30)&(r>b*.45)&(b>60)  # a red stain on the 2
light=np.clip((np.maximum(np.maximum(r,g),b)-150)/105,0,1); 
for i,c in enumerate((60,150,250)): W[:60,1480:1620,i]=np.where(bad,c+(255-c)*light*.45,W[:60,1480:1620,i])
Image.fromarray(W).save('/home/claude/fe/art/wordmark.png'); W=Image.fromarray(W); BG=(11,15,24); O='/mnt/user-data/outputs/nba14p/lab/loose4'; os.makedirs(O,exist_ok=True)
def cell(w,h,n=1,vert=False,fill=.80):
    if vert: return cell(h,w,n,fill=fill).transpose(Image.ROTATE_270)
    c=Image.new('RGB',(w,h),BG); s=min(w/n*fill/W.width,h*.62/W.height); t=W.resize((round(W.width*s),round(W.height*s)),Image.LANCZOS)
    for i in range(n): c.paste(t,(round(w*(i+.5)/n-t.width/2),(h-t.height)//2),t)
    return c
E1=[(0,384,512,512),(512,384,1024,512)]; E2=[(0,512,512,640),(512,512,1024,640)]; V=(855,512,990,853)
J={'adb/cavaliers_adboards_clevelandcavaliers':E1,'adb/adboards_frontend':E1,'adb/adboards_tutorial':E1,'adb/celtics_adboards_bostonceltics':[(0,0,512,128),(512,0,1024,128)],'adb/golden_adboards_goldenstatewarriors':[(512,0,1024,128),(0,384,512,512)],
'adb/jazz_adboards_utahjazz':E1,'adb/knicks_adboard':[(512,0,1024,128)],'adl/nuggets_adboards_denvernuggets':E1,'adl/pistons_adboards_detroitpistons':E2,'adb/superstar_adboards_detroitsuperstar':E2,'adb/pacers_adboards_indianapacers':[(512,853,854,1024)],
'adb/spurs_adboards_sanantoniospurs':[(0,256,341,384)],'adb/suns_adboards_phoenixsuns':E1+[(512,512,854,853)],'adl/timberwolves_adboards':E1+[(200,640,824,768)],'adb/wizards_adboards_washingtonwizards':[(512,0,1024,128),(0,256,512,384),(512,256,1024,384),V],
'adl/bucks_adboards_milwaukeebucks':[(0,768,512,1024),V],'adl/toronto_adboards_torontoraptors':[(855,512,960,853)],'adl/bobcats_adboards':[],
'dor/dorna_ad1':[(0,512,512,640)],'dor/dorna_template':[(0,512,512,640)],'dor/dorna_ad3':[(0,0,512,128)]}
for n in ('3wide','4wide','finals_3wide','finals_4wide','playoffs_3wide','playoffs_4wide'): J['dor/dorna_'+n]=[(0,768,2048,896)]
F=[]
for n,C in J.items():
    a=np.asarray(gnf.load(n+'.gnf')[0]).copy(); o=a.copy()
    for x0,y0,x1,y1 in C: w,h=x1-x0,y1-y0; a[y0:y1,x0:x1,:3]=np.asarray(cell(w,h,4 if w==2048 else 1,h>1.5*w))
    if 'bobcats' in n: a[256:384,342:683]=a[256:384,683:1024]  # "Buy season tickets at Bobcats.com"
    d=pic7(a); f=O+'/'+n.split('/')[1]+'.gnf'; open(f,'wb').write(d); e=abs(np.asarray(gnf.load(d)[0]).astype(int)-a)[...,:3].mean(); assert e<4,(n,e); F.append(f)
print(len(F)); open('/tmp/f','w').write(' '.join(F))
