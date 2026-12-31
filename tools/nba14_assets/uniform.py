"""A LIVE 19 uniform in a LIVE 14 uniform's place: jersey and shorts on one picture, numbers, names."""
import sys,os,struct,re,numpy as np
from anyone import *
from scipy.ndimage import map_coordinates,distance_transform_edt,gaussian_filter
H7=bytes(LIKE[:256])
def head(W,H,fmt=41):
    h=bytearray(H7); w=list(struct.unpack_from('<8I',h,16)); m=int(np.log2(max(W,H)))+1; w[1]=(w[1]&~(0x3ff<<20))|(fmt<<20); w[2]=(w[2]&~0xfffffff)|(W-1)|((H-1)<<14); w[3]=(w[3]&~(15<<16))|((m-1)<<16); w[4]=(w[4]&~(0x3fff<<13))|((W-1)<<13); struct.pack_into('<8I',h,16,*w); return bytes(h)
def pic7(q):
    H,W=q.shape[:2]; x=bytearray(bc7(q,head(W,H))); struct.pack_into('<I',x,12,len(x)); 
    w,=struct.unpack_from('<I',x,16+7*4); struct.pack_into('<I',x,16+7*4,len(x)-256); return bytes(x)
def warpim(q,m):
    h,w=q.shape[:2]; ok=~np.isnan(m[...,0]); o=np.zeros(m.shape[:2]+(q.shape[2],),'f4'); y,x=m[ok][:,1]*h-.5,m[ok][:,0]*w-.5
    for c in range(q.shape[2]): o[ok,c]=map_coordinates(q[...,c].astype('f4'),[y,x],order=1,mode='nearest')
    return o,ok
def bleed(q,ok): i=distance_transform_edt(~ok,return_distances=False,return_indices=True); return q[i[0],i[1]]
def numcol(x): nc=im(x); nc[...,:3]=bleed(nc[...,:3],nc[...,3]>160); return pic7(nc)
def uniform(d14,maps,jt,st,num,name,font):
    """d14: files of the LIVE 14 uniform; jt/st: LIVE 19 pictures (col, norm, mm, spec) of jersey and shorts; num: (col, norm); name: letters. maps: 'j2','s2' at 2048 x 4096."""
    K=lambda e:[k for k in d14 if k.endswith(e)]; out={}
    def both(k,f=lambda z,p:z,step=1):
        a,oa=warpim(f(im(jt[k]),0),maps['j'][::step,::step] if step>1 else maps['j']); s,os_=warpim(f(im(st[k]),1),maps['s'][::step,::step] if step>1 else maps['s']); ok=oa|os_; return bleed(np.where(oa[...,None],a,s),ok),oa,os_
    c,oa,os_=both('col'); c[...,3]=255; out[K('uniform_col_texture.gnf')[0]]=pic7(c)
    hp=lambda z,p: np.concatenate([np.clip(128+(z[...,:2]-np.stack([gaussian_filter(z[...,k],5) for k in range(2)],-1))*1.2,0,255),np.zeros(z.shape[:2]+(1,)),np.full(z.shape[:2]+(1,),255.)],-1)
    n,_,_=both('norm',hp,2); n[...,2]=0; n[...,3]=255; out[K('uniform_norm_texture.gnf')[0]]=pic7(n)
    m,oa2,os2=both('mm',step=2); logo=np.clip((150-m[...,:3].sum(-1))/100,0,1); H,W=m.shape[:2]
    s=np.zeros((H,W,4),'f4'); s[...,0]=255*(1-logo); s[...,1]=255*logo; s[...,2]=255; pad=distance_transform_edt(~(oa2|os2))>6; s[pad]=[0,0,255,255]; out[K('uniform_spec_texture.gnf')[0]]=pic7(s)
    q=np.zeros((H,W,4),'f4'); q[...,3]=255; up=np.arange(H)[:,None]<H*.375; q[...,0]=np.where(up,np.maximum(m[...,0],m[...,2]),0); q[...,1]=np.where(up,m[...,1],0); q[...,2]=np.where(up,0,m[...,:3].max(-1)); q[...,:3]*=(1-logo)[...,None]
    like=K('uniform_mm_texture.gnf')[0]; WW,HH=gnf.info(d14[like])[2:4]; out[like]=texture(size(q,(WW,HH)),d14[like],'')
    # numbers
    nc=im(num['col']); a=nc[...,3]; nc[...,:3]=bleed(nc[...,:3],a>160); nn=im(num['norm']); nn[...,2]=255; nn[...,3]=a; ns=np.zeros_like(nc); w=a[...,None]/255; ns[...,1:3]=255*w; ns[...,3]=255*(1-w[...,0])
    for e,z in (('num_col_texture.gnf',nc),('num_norm_texture.gnf',nn),('num_spec_texture.gnf',ns)):
        for k in K(e): out[k]=pic7(z)
    # letters in the numbers' own colour
    if K('name_col_texture.gnf') and name is not None:
        f=im(name); inner=nc[a>250][:,:3]; e=distance_transform_edt(a>200); u=nc[e>=np.percentile(e[e>0],80)][:,:3]; tint=np.median(u,0); white=f[f[...,3]>200][:,:3].std()<12 and f[f[...,3]>200][:,:3].mean()>225
        if white: f[...,:3]=tint
        else: f[...,:3]=bleed(f[...,:3],f[...,3]>160)
        out[K('name_col_texture.gnf')[0]]=pic7(f); old=d14[K('.bmpfont')[0]]; nm=re.search(rb'FullName: (.*?) 12\n',old)[1]; mine=re.search(rb'FullName: (.*?) 12\n',font)[1]; out[K('.bmpfont')[0]]=font.replace(mine,nm)
    return out
uniform.numcol=numcol
