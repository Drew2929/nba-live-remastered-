"""LIVE 19's boards and stanchion pads in LIVE 14's colours: a straight line per channel, fitted on what both games share"""
import sys,os,numpy as np; sys.path[:0]=['/home/claude/l19','/mnt/user-data/outputs/nba14p/lab/new']; import gnf; from uniform import pic7
from PIL import Image; from courtmake import paint
from scipy.ndimage import uniform_filter
def ld(p): return np.clip(np.asarray(gnf.load(open(p,'rb').read())[0]),0,255).astype('f4')
os.makedirs('out',exist_ok=True); L=[]
for n in sorted(os.listdir('ads19')):
    a,b=ld('ads/'+n),ld('ads19/'+n)
    q=b if a.shape==b.shape else np.dstack([np.asarray(Image.fromarray(b[...,c]).resize(a.shape[1::-1],3)) for c in range(4)])
    x,y=q[::4,::4,:3].reshape(-1,3),a[::4,::4,:3].reshape(-1,3); best=None
    # shared cells: where local structure agrees
    ok=np.zeros(len(x),bool); g=lambda z:z.mean(1).reshape(a.shape[0]//4,-1)
    u,v=g(x),g(y); m=lambda z:uniform_filter(z,9); cu=m(u*v)-m(u)*m(v); su,sv=np.maximum(m(u*u)-m(u)**2,0),np.maximum(m(v*v)-m(v)**2,0); r=cu/np.sqrt(su*sv+1e-3); ok=((r>.97)&(su>60)&(sv>60)).ravel(); f=ok.mean()
    if f>.02:
        K=[]
        for c in range(3):
            i=ok.copy()
            for _ in range(6): k=np.polyfit(x[i,c],y[i,c],1); e=abs(np.polyval(k,x[:,c])-y[:,c]); i=ok&(e<max(8,np.median(e[ok])*2.5))
            K.append(k)
        o=b.copy(); 
        for c in range(3): o[...,c]=np.clip(np.polyval(K[c],b[...,c]),0,255)
        how='fit '+' '.join('%.2f%+.0f'%tuple(k) for k in K)
    else: o=paint(b); how='curve'
    z=o if o.shape==a.shape else np.dstack([np.asarray(Image.fromarray(o[...,c]).resize(a.shape[1::-1],3)) for c in range(4)])
    d=(abs(z[...,:3]-a[...,:3]).max(-1)>40).mean(); L.append((n,round(float(f),3),how,round(float(d),3),a.shape[:2],b.shape[:2])); np.save('out/'+n+'.npy',np.clip(o,0,255).astype('u1'))
for l in L: print(*l)
