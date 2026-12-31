"""The arenas' signs, flags and moving boards of 2018-19 out of LIVE 19, where both games lay the picture out alike -> OUT/<name>"""
import sys,os,re; H=os.path.expanduser('~/'); sys.path[:0]=[H+'w19/conv',H+'w19']
import numpy as np, get, gnf; from outfit import *; from uniform import pic7
from PIL import Image,ImageDraw; from scipy.ndimage import uniform_filter
OUT=sys.argv[1]; S14=get.index('l14.tsv',r'gameexplorer/stadium_(\w+)_bigfile\.big$'); I=get.index('l19.tsv',r'gameexplorer/([\w\-\. ]+\.gnf)$')
W='benchplate_hawks benchplate_nuggets benchplate_pistons benchplate_clippers benchplate_grizzlies benchplate_bucks benchplate_timberwolves benchplate_sixers benchplate_raptors benchplate_wizards benchplate_bobcats dorna_hawks dorna_clippers dorna_grizzlies dorna_bucks dorna_timberwolves dorna_76ers dorna_trailblazers dorna_kings dorna_raptors dorna_bobcats clippers_tarpgraphic timberwolves_jumbo_signs timberwolves_mediacurtains timberwolves_banners_wall magic_bemagic portland_scoreboard_base bucks_banner_tp suns_champions_banners nets_banners_01 nuggets_banners_tp pistons_banners_flags_tp cavaliers_banners_tp heat_roof_flag01 heat_roof_flag02 philly_banners philly_jumbotron_logo toronto_sideline_propstables wizards_jumbotronparts kings_jumbotron_tp suns_jumbotron_tp bucks_jumbotron_tp bucks_jumbo_parts'.split()
ld=lambda b: np.clip(np.asarray(gnf.load(unchunk(b))[0]),0,255).astype('f4'); done=set(); L=[]
def fit(a,b):
    q=b if a.shape==b.shape else np.dstack([np.asarray(Image.fromarray(b[...,c]).resize(a.shape[1::-1],3)) for c in range(4)]); st=max(1,min(a.shape[:2])//256)
    x,y=q[::st,::st,:3],a[::st,::st,:3]; h=x.shape[:2]; m=lambda z:uniform_filter(z,9); u,v=x.mean(-1),y.mean(-1); su,sv=np.maximum(m(u*u)-m(u)**2,0),np.maximum(m(v*v)-m(v)**2,0); ok=(((m(u*v)-m(u)*m(v))/np.sqrt(su*sv+1e-3)>.96)&(su>60)&(sv>60)).ravel(); f=ok.mean()
    x,y=x.reshape(-1,3),y.reshape(-1,3); K=[(1.,0.)]*3; how='same'
    if f>.03:
        K=[]
        for c in range(3):
            i=ok.copy()
            for _ in range(6): k=np.polyfit(x[i,c],y[i,c],1); e=abs(np.polyval(k,x[:,c])-y[:,c]); i=ok&(e<max(8,np.median(e[ok])*2.5))
            K.append(tuple(k))
        how='fit'
        if not all(.75<k[0]<1.6 for k in K): K=[(1.,0.)]*3; how='odd'
    if how!='fit' and np.percentile(b[...,:3],.5)>=26 and np.percentile(b[...,:3],99.5)<=246: K=[(1.14,-35.)]*3; how='range'
    o=b.copy()
    for c in range(3): o[...,c]=np.clip(b[...,c]*K[c][0]+K[c][1],0,255)
    return o,f'{how} {f:.2f} '+' '.join('%.2f%+.0f'%k for k in K)
for t,e in S14.items():
    if t in('front_end','tutorial') or t.startswith(('allstar','super')): continue
    big=get.read(get.G14,e[0])
    for n,o,s in entries(big):
        k=n.lower()[:-4]
        if not n.lower().endswith('.gnf') or k not in W or k in done: continue
        q=k.replace('bobcats','hornets')+'.gnf'; a=ld(big[o:o+s]); b=ld(get.read(get.G19,max(I[q],key=lambda e:get.R19.get(e[0],-1)))); r,how=fit(a,b)
        if k=='bucks_jumbo_parts': z=a.copy(); h,w=a.shape[:2]; R=np.dstack([np.asarray(Image.fromarray(r[...,c]).resize((w,h),3)) for c in range(4)]); z[:int(h*.86),:int(w*.8)]=R[:int(h*.86),:int(w*.8)]; r=z
        open(f'{OUT}/{k}.gnf','wb').write(pic7(r)); done.add(k); L.append((k+' '+how,a,r)); print(k,a.shape[:2],r.shape[:2],how,flush=True)
print('missing',set(W)-done); T=Image.new('RGB',(6*330,(len(L)+5)//6*176))
for i,(k,a,r) in enumerate(L):
    for j,z in enumerate((a,r)): T.paste(Image.fromarray(z[...,:3].astype('u1')).resize((160,160)),(i%6*330+j*162,i//6*176+15))
    ImageDraw.Draw(T).text((i%6*330,i//6*176+1),k[:54],fill=(255,255,0))
T.save('s/std4.jpg',quality=85)
