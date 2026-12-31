"""LIVE 19 scans that wear an undershirt (13 players) or have no body picture (Muscala): skin instead, from a clean scan in the player's own tone."""
import os,sys,numpy as np
import get
from anyone import *
from scipy.ndimage import gaussian_filter as G, binary_dilation, binary_fill_holes, label
load=lambda s:{k:unchunk(get.read(get.G19,e)) for k,e in get.set19(s).items()}
SH='davisanthony cousinsdemarcus tatumjayson balllonzo gibsontaj clarksonjordan johnsonjames hensonjohn curryseth kiddgilchristmichael kaminskyfrank hezonjamario perkinskendrick'.split()
pic=lambda d,s,k:size(im(d[f'{s}_{k}.gnf']),(2048,1024))
D='townskarlanthony'; dn=load(D); don={k:pic(dn,D,k) for k in ('head_col','head_norm','head_spec','body_col')}
sat=lambda q:(q[...,:3].max(-1)-q[...,:3].min(-1))/np.maximum(q[...,:3].max(-1),1)
# where the shirt is: white on Tatum, one shirt for all
t=load('tatumjayson'); b=pic(t,'tatumjayson','body_col'); h=pic(t,'tatumjayson','head_col'); y,x=np.mgrid[0:1024,0:2048]; u,v=(x+.5)/2048,(y+.5)/1024
def big(m,n=4000):
    l,c=label(m); s=np.bincount(l.ravel()); s[0]=0; return binary_fill_holes(np.isin(l,np.where(s>n)[0]))
arm=((u<.335)|((u>.52)&(u<.815)))&(v<.47); mb=big((sat(b)<.14)&(b[...,:3].min(-1)>110)&arm); mh=big((sat(h)<.12)&(h[...,:3].min(-1)>110)&(v>.6)&(v<.999))
mouth=(sat(don['head_col'])>.42)&(don['head_col'][...,0]<150)&(v>.8); 
def fill(q,dd,m,valid,sig=60):
    m=binary_dilation(m,iterations=9); w=(valid&~binary_dilation(m,iterations=3)).astype('f4')
    r=np.log(np.maximum(q[...,:3],3))-np.log(np.maximum(dd[...,:3],3)); n=G(w,sig)+1e-5; lo=np.stack([G(r[...,c]*w,sig)/n for c in range(3)],-1); far=np.array([np.median(r[...,c][w>0]) for c in range(3)]); k=np.clip(n/.02,0,1)[...,None]; lo=lo*k+far*(1-k)
    a=G(m.astype('f4'),4)[...,None]; a=np.clip(a*1.6,0,1); a[m]=np.maximum(a[m],.5); a=np.where(m[...,None]&~binary_dilation(~m,iterations=6)[...,None],1,a); o=q.copy(); o[...,:3]=np.clip(q[...,:3]*(1-a)+dd[...,:3]*np.exp(lo)*a,0,255); return o,a
def undress(s,d):
    """d: his LIVE 19 files -> the same without the shirt."""
    d=dict(d); head=dn[f'{D}_head_spec.gnf'][:256]
    if s=='muscalamike':
        dd='leuerjon'; q=load(dd); B=pic(q,dd,'body_col'); nk=(v>.70)&(v<.80)&(u>.3)&(u<.7); f=np.median(pic(d,s,'head_col')[nk][:,:3],0)/np.median(pic(q,dd,'head_col')[nk][:,:3],0); B[...,:3]=np.clip(B[...,:3]*f,0,255); d[f'{s}_body_col.gnf']=bc7(B,head); return d
    B=pic(d,s,'body_col'); C=pic(d,s,'head_col'); a0=(u<.335)|((u>.52)&(u<.815))
    nb,_=fill(B,don['body_col'],mb,a0&(v>.2)&(v<.8)&(np.abs(sat(B)-.35)<.33)&(B[...,:3].max(-1)>40)); nh,a=fill(C,don['head_col'],mh,(v>.55)&(v<.93)&(sat(C)>.2)&(np.abs(u-.5)<.42)&(np.log(np.maximum(C[...,:3].max(-1),1)/np.maximum(don['head_col'][...,:3].max(-1),1))>-.9),30)
    d[f'{s}_body_col.gnf']=bc7(nb,head); d[f'{s}_head_col.gnf']=bc7(nh,head)
    for k in ('head_norm','head_spec'):
        z=pic(d,s,k); z=z*(1-a)+don[k]*a; d[f'{s}_{k}.gnf']=texture(z,LIKE,'') if k=='head_norm' else bc7(z,head)
    return d
