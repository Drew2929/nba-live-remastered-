import sys,os,glob
from convert import *
def smooth(a,b,x): t=np.clip((np.asarray(x)-a)/(b-a),0,1); return t*t*(3-2*t)
def unit(v): return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9)
def bc7(im,head):
    """A picture as BC7, in the layout of `head` (a 2048 x 1024 BC7 texture's header, 256 bytes)."""
    _,_,W,H,mips,_,_=gnf.info(head); assert im.shape[:2]==(H,W)
    out=bytearray(head[:256]); w1=struct.unpack_from('<I',out,20)[0]; struct.pack_into('<I',out,20,w1&~(15<<26)) # plain numbers: the game's shaders do the curve
    cur=im.astype('f4'); w,h=W,H
    for m in range(mips):
        q=np.clip(cur+.5,0,255).astype('u1'); ph,pw=max((h+3)//4*4,4),max((w+3)//4*4,4)
        q=np.pad(q,((0,ph-h),(0,pw-w),(0,0)),'edge'); out+=tile(etcpak.compress_bc7(q.tobytes(),pw,ph,None),pw//4,ph//4,16)
        nw,nh=max(w//2,1),max(h//2,1)
        a=cur[:nh*2:2] if h>1 else cur; b=cur[1:nh*2:2] if h>1 else cur; cur=(a+b)/2
        a=cur[:,:nw*2:2] if w>1 else cur; b=cur[:,1:nw*2:2] if w>1 else cur; cur=(a+b)/2
        w,h=nw,nh
    return bytes(out)
def samples(P,T,k=6):
    """Points spread over triangles, with the triangle's own normal."""
    b=np.array([(i/k,j/k,1-(i+j)/k) for i in range(k+1) for j in range(k+1-i)],'f8')
    a=P[T]; n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]); n=unit(n)
    q=np.einsum('bi,tij->tbj',b,a).reshape(-1,3); return q,np.repeat(n,len(b),0),np.repeat(np.arange(len(T)),len(b)),np.tile(b,(len(T),1))
def tuck(new,name,l,head0,hair0):
    """No skin above the hair: moves the scalp in, and the hair out, where the new shape crossed them."""
    fh,fr=f'{name}_head_lod{l}_model.mcd',f'{name}_hair_lod{l}_model.mcd'
    H,R=Model(new[fh]),Model(new[fr]); k=int(np.argmax([len(H.arrays(i)['p0']) for i in range(len(H.index))]))
    h,r=H.arrays(k)['p0'],R.arrays(0)['p0']; TH,TR=H.tris(k),R.tris(0)
    h0,r0=head0.arrays(k)['p0'][:,:3].astype('f8'),hair0.arrays(0)['p0'][:,:3].astype('f8')
    out=1 if (np.einsum('ij,ij->i',samples(r0,TR,1)[1],samples(r0,TR,1)[0]-r0.mean(0)).mean()>0) else -1
    before=None; uv=H.arrays(k)['t0'].astype('f8')
    for it in range(12):
        q,n,t,b=samples(r[:,:3].astype('f8'),TR); n=n*out; tree=cKDTree(q)
        # Skin points (over the triangles, not only the corners) under the hair before; how high now?
        sq,_,st,sb=samples(h[:,:3].astype('f8'),TH,3); s0=np.einsum('bi,bij->bj',sb,h0[TH[st]])
        q0,n0,_,_=samples(r0,TR); d0,j0=cKDTree(q0).query(s0); under=np.einsum('ij,ij->i',s0-q0[j0],n0[j0]*out); 
        ear=np.einsum('bi,bij->bj',sb,uv[TH[st]]); ear=(np.abs(np.abs(ear[:,0]-.5)-.31)<.075)&(ear[:,1]>.26)&(ear[:,1]<.56)
        was=(d0<.035)&(under<.0)&~ear
        d,j=tree.query(sq); up=np.einsum('ij,ij->i',sq-q[j],n[j]); bad=was&(up>-.0025)&(d<.06)
        cnt=int((was&(up>0)&(d<.06)).sum()); before=cnt if before is None else before
        if not bad.any(): break
        push=np.zeros(len(h)); pn=np.zeros((len(h),3))
        for c in range(3):
            v=TH[st[bad],c]; np.maximum.at(push,v,(up[bad]+.003)); np.add.at(pn,v,n[j[bad]])
        m=push>0; h[m,:3]=h[m,:3]-(unit(pn[m])*push[m][:,None]).astype('f4')
    new[fh]=bytes(H.d); return f'level {l}: skin above the hair at {before} points, after {cnt}'
def match(A,B,k=3):
    """For each point of LIVE 14's skin, the same point of LIVE 19's. The gums above and below share
    their place in the picture, so the place in space decides between equals; the triangles prove it."""
    from scipy.optimize import linear_sum_assignment
    a,b=A.arrays(k),B.arrays(k); ua,ub=a['t0'].astype('f8'),b['t0'].astype('f8'); pa,pc=a['p0'][:,:3].astype('f8'),b['p0'][:,:3].astype('f8')
    i=cKDTree(ub).query(ua)[1]; g={}; h={}
    for q,t in enumerate(ub[i]): g.setdefault(tuple(t),[]).append(q)
    for q,t in enumerate(ub): h.setdefault(tuple(t),[]).append(q)
    for t,x in g.items():
        y=h[t]
        if len(x)==1 and len(y)==1: continue
        x,y=np.array(x),np.array(y); e=pa[x]-pc[y].mean(0) if len(x)!=len(y) else pa[x]-pa[x].mean(0); f=pc[y]-pc[y].mean(0)
        r,c=linear_sum_assignment(np.linalg.norm(e[:,None]-f[None],axis=2)); i[x[r]]=y[c]
    uv=np.abs(ua-ub[i]).max(1)
    pb=np.unique(b['p0'][:,:3].round(6),axis=0,return_inverse=True)[1].reshape(-1)
    tri=lambda t: set(map(tuple,np.sort(t,1).tolist())); x,y=tri(pb[i[A.tris(k)]]),tri(pb[B.tris(k)])
    return uv,i,len(x-y),len(y)
def convert(name,d14,d19):
    """d14, d19: file name -> contents (unpacked) of the two games. Returns the changed files."""
    g14=lambda k:d14[f'{name}_{k}']; g19=lambda k:d19[f'{name}_{k}']; new={}; rep=[]
    A=Model(g14('head_lod0_model.mcd')); B=Model(g19('head_lod0_model.mcd'))
    a,b=A.arrays(3),B.arrays(3)
    dist,i,wrong,of=match(A,B)
    same=float((dist<.0015).mean()); rep.append(f'face layout the same at {same*100:.2f}% of {len(dist)} points')
    rep.append(f'triangles that join other points than in LIVE 19: {wrong} of {of}')
    if same<.98: raise ValueError('the two heads do not share a layout: '+rep[-1])
    P0=a['p0'][:,:3].copy(); UV0=a['t0'].astype('f8')
    keep=smooth(5.42,5.62,P0[:,1]) # the chest and shoulders stay where the body of LIVE 14 meets them
    D=(b['p0'][i,:3]-P0)*keep[:,None]; N19=b['n0'][i].copy(); G19=b['g0'][i].copy()
    rep.append(f'largest move {np.linalg.norm(D,axis=1).max()*12:.2f} in., mean {np.linalg.norm(D,axis=1).mean()*12:.2f} in.')
    mix=lambda uv,p: np.concatenate([uv.astype('f8')*2,p*1.0],1); uvt=cKDTree(mix(UV0,P0)); ptt=cKDTree(P0)
    def byuv(uv,p,k=3):
        d,j=uvt.query(mix(uv,p),k=k); w=1/(d+1e-6)**2; w/=w.sum(1,keepdims=True); return d,j,w
    eyes=[B.arrays(k)['p0'][:,:3].mean(0)-A.arrays(k)['p0'][:,:3].mean(0) for k in (0,1)]
    eyeat=[A.arrays(k)['p0'][:,:3].mean(0) for k in (0,1)]
    for l in range(6):
        for part in ('head','hair','headband'):
            f=f'{part}_lod{l}_model.mcd'
            if f'{name}_{f}' not in d14: continue
            m=Model(g14(f))
            for k in range(len(m.index)):
                v=m.arrays(k); p=v['p0'][:,:3].copy(); n=len(p)
                if part=='head' and n>300 and 't0' in v: # the skin
                    d,j,w=byuv(v['t0'],p); near=j[:,0]
                    move=(D[j]*w[...,None]).sum(1); kk=keep[near][:,None]
                    # points on a seam of the picture are there twice: they stay together
                    _,same=np.unique(p.round(5),axis=0,return_inverse=True); same=same.reshape(-1); c=np.bincount(same)
                    move=np.stack([np.bincount(same,move[:,q])/c for q in range(3)],1)[same]
                    v['p0'][:,:3]=p+move
                    if l==0: near=np.arange(n) if np.allclose(p,P0) else near
                    if 'n0' in v: v['n0'][:]=unit(v['n0']*(1-kk)+N19[near]*kk)
                    if 'g0' in v:
                        g=v['g0'][:,:3]*(1-kk)+G19[near][:,:3]*kk; v['g0'][:,:3]=unit(g)
                elif part=='head': # eyes, and what lies round them
                    c=p.mean(0); e=[np.linalg.norm(c-x) for x in eyeat]
                    if min(e)<.06: v['p0'][:,:3]=p+eyes[int(np.argmin(e))]
                    else:
                        s=(p[:,:1]<0).astype('f4'); v['p0'][:,:3]=p+eyes[0]*(1-s)+eyes[1]*s if abs(eyeat[0][0])>.05 and eyeat[0][0]>0 else p+eyes[1]*(1-s)+eyes[0]*s
                else: # hair and headband follow the skin under them
                    d,j=ptt.query(p,k=6); w=1/(d+1e-3); w/=w.sum(1,keepdims=True); v['p0'][:,:3]=p+(D[j]*w[...,None]).sum(1)
            new[f'{name}_{f}']=bytes(m.d)
        if f'{name}_hair_lod{l}_model.mcd' in new: rep.append(tuck(new,name,l,Model(g14(f'head_lod{l}_model.mcd')),Model(g14(f'hair_lod{l}_model.mcd'))))
    # Pictures.
    big0=lambda q:np.array(Image.fromarray(q.astype('u1'),'RGBA').resize((2048,1024),Image.LANCZOS)).astype('f4') if q.shape[:2]!=(1024,2048) else q
    def im(x): return gnf.load(bytes(x))[0].astype('f4') # from memory: several workers run at once
    n19=big0(im(g19('head_norm.gnf'))); nn=n19.copy(); nn[...,2:]=np.clip(n19[...,:2]+n19[...,2:]-128,0,255)
    big=lambda q:np.array(Image.fromarray(q.astype('u1'),'RGBA').resize((2048,1024),Image.LANCZOS)).astype('f4') if q.shape[:2]!=(1024,2048) else q
    s14,s19=big(im(g14('head_spec.gnf'))),big(im(g19('head_spec.gnf'))); ss=s14.copy(); ss[...,1]=s19[...,3]*s19[...,2]/255; ss[...,3]=255
    head=g19('head_spec.gnf')[:256] if gnf.info(g19('head_spec.gnf'))[2:4]==(2048,1024) else g19('head_col.gnf')[:256]
    c14,c19=big(im(g14('head_col.gnf'))),big(im(g19('head_col.gnf'))); H,W=c14.shape[:2]; y,x=np.mgrid[0:H,0:W]; y=y/H; x=x/W
    from scipy.ndimage import gaussian_filter
    lum=gaussian_filter(c14[...,:3].mean(2),2.0); away=np.maximum(smooth(.29,.24,x)*1.0,smooth(.71,.76,x)); away=np.maximum(away,smooth(.21,.17,y))*smooth(.78,.70,y)
    k=(smooth(62,40,lum)*away)[...,None]; cc=c19.copy(); cc[...,:3]=c19[...,:3]*(1-k)+c14[...,:3]*k
    new[f'{name}_head_col.gnf']=bc7(cc,head)
    new[f'{name}_head_norm.gnf']=bc7(nn,head); new[f'{name}_head_spec.gnf']=bc7(ss,head)
    return new,rep
if __name__=='__main__':
    name=sys.argv[1]
    d14={os.path.basename(f):open(f,'rb').read() for f in glob.glob('c14/*')}; d19={os.path.basename(f):open(f,'rb').read() for f in glob.glob('c19/*')}
    new,rep=convert(name,d14,d19); print('\n'.join(map(str,rep))); os.makedirs('n14',exist_ok=True)
    for f in d14: open('n14/'+f,'wb').write(new.get(f,d14[f]))
    big=open(f'a14/player_{name}_bigfile.big','rb').read(); out=pack(big,{f:chunk(x) for f,x in new.items()})
    os.makedirs('mods',exist_ok=True); open(f'mods/Player_JamesLebron_Bigfile.big','wb').write(out); print(len(new),'files changed;',len(big),'->',len(out))
    # what was written, read back
    got={n:unchunk(out[o:o+s]) for n,o,s in entries(out)}; assert all(got[n]==new.get(n,d14[n]) for n in got) and len(got)==len(d14); print('read back: all',len(got),'files right')
