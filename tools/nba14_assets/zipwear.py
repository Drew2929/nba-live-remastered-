"""The coaches' quarter-zips: cloth, zip, collar and small club sign, out of LIVE 19's warm-up jacket (picture 2048 x 2048, floats 0..255)."""
import numpy as np
from scipy.ndimage import gaussian_filter as G, binary_dilation as D
from scipy.ndimage import binary_fill_holes as F
GREY,BLACK,NAVY=(150,152,156),(33,33,36),(30,36,56)
CLOTH=dict(nets=GREY,spurs=GREY,raptors=GREY,pistons=GREY,mavericks=GREY,knicks=GREY,wizards=GREY,clippers=GREY,bulls=GREY,lakers=GREY,kings=GREY,warriors=GREY,hornets=GREY,rockets=GREY,
 heat=BLACK,trailblazers=BLACK,hawks=BLACK,cavaliers=BLACK,suns=BLACK,magic=BLACK,jazz=NAVY,nuggets=NAVY,pacers=NAVY,pelicans=NAVY,grizzlies=NAVY,thunder=NAVY,timberwolves=NAVY,celtics=(24,62,46),bucks=(32,46,38))
CLOTH['76ers']=GREY
def box(a,u0,u1,v0,v1): H,W=a.shape[:2]; return np.s_[int(round(v0*H)):int(round(v1*H)),int(round(u0*W)):int(round(u1*W))]
def bridge(a,u0,u1,v0,v1): # across a strip: from one side to the other
    s=box(a,u0,u1,v0,v1); q=a[s]; n=q.shape[1]; w=max(4,n//3); y,x=s; L=a[y,max(0,x.start-w):x.start]; R=a[y,x.stop:x.stop+w]; t=np.linspace(0,1,n)[None,:,None]
    L=L if L.shape[1] else R; R=R if R.shape[1] else L; tile=lambda z,flip: np.concatenate([z[:,::-1],z]*(n//(2*z.shape[1])+2),1)[:,:n]
    a[s]=tile(L,0)*(1-t)+tile(R,0)[:,::-1]*t
ZIP=(.2645,.2895); QEND=.615
def sides(a,smooth): # the long zip below the chest, the side zips, the tabs and trims
    bridge(a,*ZIP,QEND,.988)
    for b in((.5265,.563,.68,.99),(.932,.968,.68,.99)): bridge(a,*b)
def jacket(col,team,seed=3):
    """col: LIVE 19's jacket -> the quarter-zip"""
    a=col.astype('f4').copy(); H=a.shape[0]; lum=a[...,:3].mean(-1); c0=np.median(a[box(a,.06,.24,.62,.95)][...,:3].reshape(-1,3),0)
    s=box(a,.13,.40,.443,.545); q=a[s][...,:3]; far=np.abs(q-c0*(q.mean(-1)/c0.mean())[...,None].clip(.8,1.2)).max(-1); far=np.maximum(far,np.abs(q.mean(-1)-c0.mean())); x=np.linspace(.13,.40,q.shape[1]); al=np.clip((far-14)/22,0,1); al[:,(x>.262)&(x<.292)]=0; al=al*G(D(al>.6,iterations=3).astype('f4'),1.2).clip(0,1)
    big=G(al,6)>.03; al=np.where(big&(G(al,3)>.22),al,0)
    if CLOTH[team] is GREY: al=np.maximum(al,F(al>.5).astype('f4'))
    sh=lum/np.maximum(G(lum,24),1); base=lum/max(c0.mean(),1); f=np.clip(.5*np.clip(sh,.8,1.2)+.5*np.clip(G(base,10),.88,1.1),.82,1.15); f=np.where(base<.72,.96,f) # dark trims become cloth
    f[s]=np.where(G(al,3)>.02,1,f[s]); T=np.array(CLOTH[team],'f4'); r=np.random.default_rng(seed); n=r.normal(0,1,(H,H)); heather=G(n,(.6,5))*2.6+G(n[::-1],(1,1.2)); heather=heather/heather.std()
    k=.045 if T.mean()>100 else .05; o=np.ones((H,H,3),'f4')*T*(f*(1+k*heather))[...,None]
    logo=a[s][...,:3]; 
    if T.mean()>100: w=(logo.min(-1)>185)[...,None]*0 # white stays white on grey, as on his picture
    o[s]=o[s]*(1-al[...,None])+logo*al[...,None]
    o4=np.dstack([o,np.full((H,H),float(np.median(a[...,3])) if a.shape[2]>3 else 255.)]); sides(o4,1)
    dark=np.array([24,24,27],'f4') if T.mean()>60 else T*.45+6
    def line(u0,u1,v0,v1,c,soft=1.): z=np.zeros((H,H),'f4'); z[box(z,u0,u1,v0,v1)]=1; z=G(z,soft)[...,None]; o4[...,:3]=o4[...,:3]*(1-z)+np.array(c)*z
    mid=.2735 # the zip runs slightly aslant
    for i in range(40):
        v=.44+(QEND-.44)*i/40; m=mid+(v-.44)*.012; line_v=(v,v+(QEND-.44)/40+.0005); s2=box(o4,m-.005,m+.005,*line_v); o4[s2][...,:3]*=.80; s3=box(o4,m-.0032,m+.0032,*line_v); o4[s3]=np.r_[dark,o4[s3][...,3].mean() if o4[s3].size else 255]
        s4=box(o4,m-.0009,m+.0009,*line_v); o4[s4]=np.r_[dark*1.0+70,255] if i%2 else np.r_[dark,255]
    bar=box(o4,mid-.004,mid+.008,QEND-.002,QEND+.002); o4[bar][...,:3]*=.7 # the bar tack at its end
    # the collar: outside v .27-.35, the yoke below to .38, inside .37-.45
    cs=box(o4,.605,.915,.255,.388); o4[cs][...,:3]=T*(1+k*heather[cs][...,None]); ci=box(o4,.605,.915,.388,.485); o4[ci][...,:3]=T*.82*(1+k*heather[ci][...,None])
    line(.605,.915,.3492,.3506,T*.62,.8); line(.605,.915,.2745,.2752,T*.82,.6)
    for u0,u1 in((.6195,.6232),(.8968,.9005)): line(u0,u1,.268,.35,dark,.6); line(u0,u1,.393,.472,dark,.6)
    o4[...,:3]=np.clip(o4[...,:3],0,255); return o4
def flat(nrm,u0,u1,v0,v1): s=box(nrm,u0,u1,v0,v1); nrm[s]=np.median(nrm[::16,::16].reshape(-1,nrm.shape[2]),0)
def jacket_norm(n):
    a=n.astype('f4').copy(); bridge(a,*ZIP,QEND,.988)
    for b in((.5265,.563,.68,.99),(.932,.968,.68,.99)): bridge(a,*b)
    for b in((.605,.915,.255,.485),(.05,.125,.09,.142),(.135,.24,.47,.515),(.305,.39,.448,.53)): flat(a,*b)
    m=np.median(a[::16,::16].reshape(-1,a.shape[2]),0); a[...,:2]=m[:2]+(a[...,:2]-m[:2])*1.0; return a
def trousers(col):
    a=col.astype('f4').copy(); H=a.shape[0]; lum=a[...,:3].mean(-1); m0=np.median(lum)
    for u0,u1 in((.30,.41),(.62,.71)): lum[box(a,u0,u1,.19,.32)]=lum[box(a,u0,u1,.33,.46)]
    lum=np.where(D(lum>max(60,m0*2.2),iterations=int(H/170)),m0,lum); f=np.clip(lum/np.maximum(G(lum,30),1),.8,1.2); b=np.array([27,27,30],'f4'); o=a.copy(); o[...,:3]=b*f[...,None]
    for u0,u1 in((.225,.262),(.765,.815)): bridge(o,u0,u1,.0,.985)
    return np.clip(o,0,255)
def trousers_norm(n):
    a=n.astype('f4').copy()
    for u0,u1 in((.195,.262),(.765,.835)): bridge(a,u0,u1,.0,.985)
    for b in((.31,.40,.21,.30),(.63,.70,.21,.30)): flat(a,*b)
    return a
