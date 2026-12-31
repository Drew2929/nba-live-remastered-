"""Players' warm-ups of 2017-19 on LIVE 14's long-sleeved shirt and trousers: the club's colour, the maker's sign, the club's mark, the league's on the sleeve, zip and cuffs."""
import numpy as np
from scipy.ndimage import map_coordinates,distance_transform_edt,binary_dilation,gaussian_filter,label
W,H=1024,2048
# places on LIVE 14's picture (x0,y0,x1,y1): chest, sleeve, trousers
ZJ=[(110,120,250,230),(288,110,440,250),(236,704,330,790)]; ZP=[(320,1350,440,1440),(610,1345,690,1440)]
def warpim(q,m):
    h,w=q.shape[:2]; ok=~np.isnan(m[...,0]); o=np.zeros(m.shape[:2]+(q.shape[2],),'f4'); y,x=m[ok][:,1]*h-.5,m[ok][:,0]*w-.5
    for c in range(q.shape[2]): o[ok,c]=map_coordinates(q[...,c].astype('f4'),[y,x],order=1,mode='nearest')
    return o,ok
def flat(q): # the cloth's own colour: the commonest
    a=q[...,:3].reshape(-1,3); m=np.median(a,0); d=np.abs(a-m).max(1)<12; return a[d].mean(0)
def signs(q): # LIVE 19's shine picture marks the signs
    a=np.abs(q[...,:3].astype('f4')-np.median(q[...,:3].reshape(-1,3),0)).max(-1); return np.clip(a/50,0,1)
def design(jc,js,pc,ps,maps):
    """colour and shine pictures of jacket and trousers -> colour (H,W,3), where the signs are (H,W)"""
    j,_j=warpim(jc,maps['j']); p,_p=warpim(pc,maps['p']); bj,bp=flat(jc),flat(pc); kj,_=warpim(signs(js)[...,None],maps['j']); kp,_=warpim(signs(ps)[...,None],maps['p'])
    yy,xx=np.mgrid[0:H,0:W]; o=np.where((yy<1228)[...,None],bj,bp).astype('f4'); sign=np.zeros((H,W),'f4')
    g=np.random.default_rng(1).normal(0,1,(H,W)); g=gaussian_filter(g,.8); o*=(1+.035*g/g.std())[...,None]
    dark=np.array([34,30,31.])
    def band(m): o[m]=dark*(1+.03*g[m,None])
    band((np.abs(xx-272)<5)&(yy>120)&(yy<692)); band((yy>1168)&(yy<1228))
    for z,q,k in [(z,j,kj) for z in ZJ]+[(z,p,kp) for z in ZP]:
        s=(slice(z[1],z[3]),slice(z[0],z[2])); a=np.clip(gaussian_filter(np.where(k[s][...,0]>.3,1.,0.),.8)*1.15,0,1); o[s]=o[s]*(1-a[...,None])+q[s][...,:3]*a[...,None]; sign[s]=np.maximum(sign[s],a)
    return o.clip(0,255),sign
def smooth(n):
    """LIVE 14's folds without the stitched signs of 2013 (words, maker, stripes)"""
    a=n[...,:2].astype('f4'); m=np.zeros(a.shape[:2],'f4')
    for x0,y0,x1,y1 in [(125,180,385,275),(148,108,208,148),(360,632,462,684),(728,40,758,82),(246,698,352,1236),(672,698,778,1236),(246,1330,352,2048),(672,1330,778,2048)]: m[y0:y1,x0:x1]=1
    m=gaussian_filter(m,4)[...,None]; s=np.stack([gaussian_filter(a[...,c],9) for c in range(2)],-1); return a*(1-m)+s*m
def bc5(rg,like,gnf,tile):
    """two-channel picture with all its sizes, in the frame of `like`"""
    import etcpak
    out=bytearray(like[:256]); h,w=rg.shape[:2]; cur=rg; mips=gnf.info(like)[4]
    for k in range(mips):
        H,W=cur.shape[:2]; p=np.pad(cur,((0,-H%4),(0,-W%4),(0,0)),'edge').clip(0,255).round().astype('u1'); b=[]
        for c in range(2): q=np.zeros(p.shape[:2]+(4,),'u1'); q[...,3]=p[...,c]; b.append(np.frombuffer(etcpak.compress_bc3(np.ascontiguousarray(q).tobytes(),p.shape[1],p.shape[0]),'u1').reshape(-1,16)[:,:8])
        out+=tile(np.concatenate(b,1).tobytes(),p.shape[1]//4,p.shape[0]//4,16)
        if max(H,W)>1: nh,nw=max(H//2,1),max(W//2,1); cur=cur[:nh*2 if H>1 else 1,:nw*2 if W>1 else 1].reshape(nh,2 if H>1 else 1,nw,2 if W>1 else 1,2).mean((1,3))
    out+=like[len(out):]; assert len(out)==len(like),(len(out),len(like)); return bytes(out)
